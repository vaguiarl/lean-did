//! Batch client for three pre dates. Dates, donor pool, outcome series, treatment
//! horizon, ridge and fitted time weights stay fixed. Only the treated means change.
//! Compute all donor slopes once. A box bound can certify full support without a
//! donor scan. If it fails, evaluate the weights and fall back on a genuine face
//! change. Reference and fast routes share identical preprocessing.
use super::*;
use std::convert::TryInto;

type V = [f64; 3];
fn dot(a: V, b: V) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

struct Batch {
    mean: V,
    slope: Vec<V>,
    low: V,
    high: V,
    intercept: f64,
    correction: V,
    time: V,
}
#[derive(PartialEq, Debug, Clone, Copy)]
enum Route {
    Direct,
    Scan,
    Active,
    Refit,
}
impl Batch {
    fn new(data: &Data, p: &Prepared, l: &[f64]) -> Self {
        let time: V = l.try_into().unwrap();
        let n = p.x.len() as f64;
        let mut mean = [0.; 3];
        let mut intercept = 0.;
        for (x, y) in p.x.iter().zip(&data.donors) {
            for j in 0..3 {
                mean[j] += x[j] / n;
            }
            intercept += (y[3] - dot(time, [y[0], y[1], y[2]])) / n;
        }
        let z: Vec<V> =
            p.x.iter()
                .map(|v| std::array::from_fn(|j| v[j] - mean[j]))
                .collect();
        let mut a = vec![vec![0.; 3]; 3];
        for j in 0..3 {
            for k in 0..3 {
                a[j][k] = z.iter().map(|v| v[j] * v[k]).sum::<f64>();
            }
            a[j][j] += p.ridge;
        }
        let mut slope = vec![[0.; 3]; z.len()];
        let mut low = [f64::INFINITY; 3];
        let mut high = [f64::NEG_INFINITY; 3];
        let mut correction = [0.; 3];
        for j in 0..3 {
            let mut rhs = vec![0.; 3];
            rhs[j] = 1.;
            let col: V = reference::linear(a.clone(), rhs)
                .unwrap()
                .try_into()
                .unwrap();
            for (i, (row, y)) in z.iter().zip(&data.donors).enumerate() {
                let v = dot(col, *row);
                slope[i][j] = v;
                low[j] = low[j].min(v);
                high[j] = high[j].max(v);
                let residual = intercept + dot(time, [y[0], y[1], y[2]]) - y[3];
                correction[j] += v * residual;
            }
        }
        Self {
            mean,
            slope,
            low,
            high,
            intercept,
            correction,
            time,
        }
    }
    fn predict(
        &self,
        data: &Data,
        p: &Prepared,
        y: &[f64; 4],
        fast: bool,
        small: bool,
    ) -> (f64, Route) {
        let mu = (y[0] + y[1] + y[2]) / 3.;
        let delta: V = std::array::from_fn(|j| y[j] - mu - self.mean[j]);
        let base = 1. / self.slope.len() as f64;
        if fast {
            let mut bound = base;
            for j in 0..3 {
                bound += (self.low[j] * delta[j]).min(self.high[j] * delta[j]);
            }
            // Conservative numerical margin for these data, with no directed rounding.
            if bound > 1e-12 {
                let t = y[3] - dot(self.time, [y[0], y[1], y[2]]) - self.intercept;
                return (t + dot(self.correction, delta), Route::Direct);
            }
        }
        // Both routes can stop as soon as a negative donor weight is found.
        let mut z = 0.;
        for (q, d) in self.slope.iter().zip(&data.donors) {
            let wi = base + dot(*q, delta);
            if wi < 0. {
                let yc = reference::centered(&y[..3]);
                if small {
                    let initial: Vec<_> =
                        self.slope.iter().map(|q| base + dot(*q, delta)).collect();
                    if let Some(w) = support_solve(p, &yc, &initial) {
                        return (effect(data, y, &w, &self.time), Route::Active);
                    }
                }
                let w = reference::donor(&p.x, &yc, p.ridge);
                return (effect(data, y, &w, &self.time), Route::Refit);
            }
            z += wi * (d[3] - dot(self.time, [d[0], d[1], d[2]]));
        }
        (y[3] - dot(self.time, [y[0], y[1], y[2]]) - z, Route::Scan)
    }
}

// The support formula solves the equality-constrained problem on S. For every
// donor, its score is also the reduced-gradient sign test: inactive scores <= 0
// are precisely the inactive KKT inequalities in exact arithmetic. Simultaneous
// support updates can cycle, so 16 passes is a bound, not a convergence claim.
// No negative score is clipped into a returned candidate: changed signs trigger
// another solve. Every returned face solution passes original-objective guards.
fn support_solve(p: &Prepared, y: &[f64], initial: &[f64]) -> Option<Vec<f64>> {
    let mut active: Vec<_> = initial.iter().map(|v| v.is_finite() && *v > 0.).collect();
    if !p.ridge.is_finite() || p.ridge <= 0. {
        return None;
    }
    for _ in 0..16 {
        let count = active.iter().filter(|v| **v).count();
        if count == 0 {
            return None;
        }
        let base = 1. / count as f64;
        let mut mean = [0.; 3];
        for (x, on) in p.x.iter().zip(&active) {
            if *on {
                for j in 0..3 {
                    mean[j] += x[j] * base;
                }
            }
        }
        let mut a = vec![vec![0.; 3]; 3];
        for j in 0..3 {
            a[j][j] = p.ridge;
        }
        for (x, on) in p.x.iter().zip(&active) {
            if *on {
                for j in 0..3 {
                    for k in 0..3 {
                        a[j][k] += (x[j] - mean[j]) * (x[k] - mean[k]);
                    }
                }
            }
        }
        let rhs = (0..3).map(|j| y[j] - mean[j]).collect();
        let v = reference::linear(a, rhs)?;
        let scores: Vec<f64> =
            p.x.iter()
                .map(|x| base + (0..3).map(|j| (x[j] - mean[j]) * v[j]).sum::<f64>())
                .collect();
        if !scores.iter().all(|v| v.is_finite()) {
            return None;
        }
        let next: Vec<_> = scores.iter().map(|v| *v > 0.).collect();
        if next != active {
            active = next;
            continue;
        }
        let w: Vec<_> = scores
            .iter()
            .zip(&active)
            .map(|(v, on)| if *on { *v } else { 0. })
            .collect();
        if (w.iter().sum::<f64>() - 1.).abs() >= 1e-9 {
            return None;
        }
        let g = reference::grad(&p.x, y, &w, p.ridge);
        if !g.iter().all(|v| v.is_finite()) {
            return None;
        }
        let lo = g
            .iter()
            .zip(&active)
            .filter(|(_, on)| **on)
            .map(|(g, _)| *g)
            .fold(f64::INFINITY, f64::min);
        let hi = g
            .iter()
            .zip(&active)
            .filter(|(_, on)| **on)
            .map(|(g, _)| *g)
            .fold(f64::NEG_INFINITY, f64::max);
        if hi - lo >= 1e-9 || g.iter().zip(&active).any(|(g, on)| !*on && *g < hi - 1e-9) {
            return None;
        }
        let gap = reference::fw_gap(&p.x, y, &w, p.ridge);
        if !gap.is_finite() || gap.abs() >= 1e-9 {
            return None;
        }
        return Some(w);
    }
    None
}

pub(super) fn run(data: &Data, p: &Prepared, l: &[f64], batches: usize) {
    // Fixed-seed resampling supplies distinct mean vectors for a workload test.
    // The draws are not a bootstrap procedure for inference.
    let mut seed = 7919_u64;
    let mut means = vec![p.y];
    for _ in 1..256 {
        let mut a = [0.; 4];
        for _ in &data.treated {
            seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
            let row = data.treated[((seed >> 32) as usize) % data.treated.len()];
            for j in 0..4 {
                a[j] += row[j] / data.treated.len() as f64;
            }
        }
        means.push(a);
    }
    let cache = Batch::new(data, p, l);
    let mut stats = [0_usize; 4];
    let mut worst = 0f64;
    let mut weight_error = 0f64;
    let mut objective_error = 0f64;
    let mut max_gap = 0f64;
    let mut sum_error = 0f64;
    for y in &means {
        let (tau, route) = cache.predict(data, p, y, true, true);
        stats[route as usize] += 1;
        let (scan, _) = cache.predict(data, p, y, false, true);
        let yc = reference::centered(&y[..3]);
        let w = reference::donor(&p.x, &yc, p.ridge);
        let check = effect(data, y, &w, l);
        assert!(tau.is_finite() && check.is_finite() && scan.is_finite());
        worst = worst.max((tau - check).abs()).max((scan - check).abs());
        let delta: V = std::array::from_fn(|j| yc[j] - cache.mean[j]);
        let scores: Vec<_> = cache
            .slope
            .iter()
            .map(|q| 1. / p.x.len() as f64 + dot(*q, delta))
            .collect();
        let candidate = if scores.iter().any(|v| *v < 0.) {
            support_solve(p, &yc, &scores).unwrap_or_else(|| reference::donor(&p.x, &yc, p.ridge))
        } else {
            scores
        };
        assert!(candidate.iter().all(|v| v.is_finite() && *v >= 0.));
        weight_error = weight_error.max(maxdiff(&candidate, &w));
        objective_error = objective_error.max(
            (reference::obj(&p.x, &yc, &candidate, p.ridge)
                - reference::obj(&p.x, &yc, &w, p.ridge))
            .abs(),
        );
        max_gap = max_gap.max(reference::fw_gap(&p.x, &yc, &candidate, p.ridge).abs());
        sum_error = sum_error.max((candidate.iter().sum::<f64>() - 1.).abs());
    }
    assert!(
        worst < 1e-10
            && weight_error < 1e-9
            && objective_error < 1e-10
            && max_gap < 1e-9
            && sum_error < 1e-9
    );
    println!("  fixed_design: targets={} direct={} scan={} active={} projected_fallback={} max_effect_error={worst:.3e} max_weight_error={weight_error:.3e} max_objective_error={objective_error:.3e} max_gap={max_gap:.3e} max_sum_error={sum_error:.3e}", means.len(), stats[0], stats[1], stats[2], stats[3]);
    // Each timing includes cache construction and all 256 effects. Inputs and
    // diagnostics are shared/outside. One block per batch limits the slow control.
    let block = |guard: bool, small: bool| {
        let c = Batch::new(black_box(data), black_box(p), black_box(l));
        let mut checksum = 0.;
        for y in black_box(&means) {
            checksum += black_box(c.predict(data, p, y, guard, small).0);
        }
        checksum
    };
    benchmark(
        "batch256_projected_scan_vs_guard_control",
        1,
        batches,
        |fast| block(fast, false),
    );
    benchmark(
        "batch256_projected_scan_vs_small_guard",
        1,
        batches,
        |fast| {
            if fast {
                block(true, true)
            } else {
                block(false, false)
            }
        },
    );
    benchmark("batch256_small_scan_vs_small_guard", 1, batches, |fast| {
        block(fast, true)
    });
}
