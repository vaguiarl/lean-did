//! Dependency-free comparison against the unchanged original Rust solver.
//! Compile: rustc -O accelerated.rs -o /tmp/sdid-accelerated
//! Run: /tmp/sdid-accelerated /path/to/fresh/panel.csv [repeats=50] [batches=11]
//!
//! The positive-ridge donor objective and zero-ridge time objective are unchanged.
//! The analytical candidate solves the equality-constrained donor problem. It is
//! accepted only if finite, nonnegative, simplex-feasible and numerically KKT-valid;
//! otherwise the exact same projected+polish reference is called, without clipping.
//! These floating-point guards are numerical checks, not a machine-code proof.
//! Full-fit timings include fresh treated averaging, variance/ridge calculation,
//! centering, donor fitting, time fitting and effect calculation. Parsing/pool
//! selection and comparison diagnostics are excluded from BOTH routes. Every fit
//! starts afresh: no fitted weights, factorization or preprocessing is cached.
//! Donor-only timings share prepared data, explicitly measuring a narrower scope.
//! Median batches alternate route order; these are warm-process cold fits, not
//! process-start or cold-cache measurements. Timing evidence is host-specific.

use std::collections::BTreeMap;
use std::hint::black_box;
use std::time::Instant;

#[allow(dead_code)]
mod reference {
    include!("main.rs");
    pub fn donor(x: &[Vec<f64>], y: &[f64], ridge: f64) -> Vec<f64> {
        let (w, _) = projected(x, y, ridge, 1e-13);
        polish(x, y, ridge, &w)
    }
    pub fn centered(v: &[f64]) -> Vec<f64> {
        center(v)
    }
    pub fn linear(a: Vec<Vec<f64>>, b: Vec<f64>) -> Option<Vec<f64>> {
        solve(a, b)
    }
    pub fn time(x: &[Vec<f64>], y: &[f64]) -> Vec<f64> {
        time_faces(x, y)
    }
    pub fn obj(x: &[Vec<f64>], y: &[f64], w: &[f64], r: f64) -> f64 {
        objective(x, y, w, r)
    }
    pub fn fw_gap(x: &[Vec<f64>], y: &[f64], w: &[f64], r: f64) -> f64 {
        gap(x, y, w, r)
    }
    pub fn grad(x: &[Vec<f64>], y: &[f64], w: &[f64], r: f64) -> Vec<f64> {
        gradient(x, y, w, r)
    }
}

fn candidate(x: &[Vec<f64>], y: &[f64], ridge: f64) -> Option<Vec<f64>> {
    let n = x.len();
    let p = y.len();
    if n == 0 || !ridge.is_finite() || ridge <= 0. {
        return None;
    }
    let mut mean = vec![0.; p];
    for row in x {
        for j in 0..p {
            mean[j] += row[j] / n as f64;
        }
    }
    let mut a = vec![vec![0.; p]; p];
    for j in 0..p {
        a[j][j] = ridge;
    }
    for row in x {
        for j in 0..p {
            for k in 0..p {
                a[j][k] += (row[j] - mean[j]) * (row[k] - mean[k]);
            }
        }
    }
    let b = y.iter().zip(&mean).map(|(a, b)| a - b).collect();
    let v = reference::linear(a, b)?;
    Some(
        x.iter()
            .map(|row| 1. / n as f64 + (0..p).map(|j| (row[j] - mean[j]) * v[j]).sum::<f64>())
            .collect(),
    )
}

fn analytical(x: &[Vec<f64>], y: &[f64], ridge: f64) -> (Vec<f64>, bool) {
    if let Some(w) = candidate(x, y, ridge) {
        // Strict nonnegativity: even a tiny negative entry triggers fallback.
        // The absolute KKT tolerance matches the original polish certificate;
        // checking gradient spread additionally prevents an infeasible gap from
        // accidentally passing through cancellation.
        if w.iter().all(|v| v.is_finite() && *v >= 0.) && (w.iter().sum::<f64>() - 1.).abs() < 1e-9
        {
            let g = reference::grad(x, y, &w, ridge);
            let lo = g.iter().copied().fold(f64::INFINITY, f64::min);
            let hi = g.iter().copied().fold(f64::NEG_INFINITY, f64::max);
            if g.iter().all(|v| v.is_finite())
                && hi - lo < 1e-9
                && reference::fw_gap(x, y, &w, ridge).abs() < 1e-9
            {
                return (w, false);
            }
        }
    }
    (reference::donor(x, y, ridge), true)
}

mod repeated;
struct Data {
    donors: Vec<[f64; 4]>,
    treated: Vec<[f64; 4]>,
}
struct Prepared {
    y: [f64; 4],
    x: Vec<Vec<f64>>,
    yc: Vec<f64>,
    ridge: f64,
}
fn prepare(data: &Data) -> Prepared {
    assert_eq!(data.treated.len(), 40);
    let mut y = [0.; 4];
    for row in &data.treated {
        for t in 0..4 {
            y[t] += row[t] / 40.;
        }
    }
    let differences: Vec<_> = data
        .donors
        .iter()
        .flat_map(|c| [c[1] - c[0], c[2] - c[1]])
        .collect();
    let dm = differences.iter().sum::<f64>() / differences.len() as f64;
    let sigma =
        differences.iter().map(|d| (d - dm).powi(2)).sum::<f64>() / differences.len() as f64;
    let ridge = 40f64.sqrt() * sigma * 3.;
    assert!(ridge > 0.);
    Prepared {
        y,
        x: data
            .donors
            .iter()
            .map(|c| reference::centered(&c[..3]))
            .collect(),
        yc: reference::centered(&y[..3]),
        ridge,
    }
}
fn time_data(data: &Data) -> (Vec<Vec<f64>>, Vec<f64>) {
    (
        (0..3)
            .map(|t| reference::centered(&data.donors.iter().map(|c| c[t]).collect::<Vec<_>>()))
            .collect(),
        reference::centered(&data.donors.iter().map(|c| c[3]).collect::<Vec<_>>()),
    )
}
fn effect(data: &Data, y: &[f64; 4], w: &[f64], l: &[f64]) -> f64 {
    let mut synthetic = [0.; 4];
    for (c, wi) in data.donors.iter().zip(w) {
        for t in 0..4 {
            synthetic[t] += wi * c[t];
        }
    }
    (y[3] - synthetic[3]) - (0..3).map(|t| l[t] * (y[t] - synthetic[t])).sum::<f64>()
}
struct Fit {
    w: Vec<f64>,
    l: Vec<f64>,
    effect: f64,
    fallback: bool,
}
fn fit(data: &Data, fast: bool) -> Fit {
    let p = prepare(data);
    let (w, fallback) = if fast {
        analytical(&p.x, &p.yc, p.ridge)
    } else {
        (reference::donor(&p.x, &p.yc, p.ridge), false)
    };
    let (tx, ty) = time_data(data);
    let l = reference::time(&tx, &ty);
    let effect = effect(data, &p.y, &w, &l);
    Fit {
        w,
        l,
        effect,
        fallback,
    }
}
fn maxdiff(a: &[f64], b: &[f64]) -> f64 {
    a.iter()
        .zip(b)
        .map(|(a, b)| (a - b).abs())
        .fold(0., f64::max)
}
fn median(v: &mut [f64]) -> f64 {
    v.sort_by(f64::total_cmp);
    v[v.len() / 2]
}
fn batch<T>(repeats: usize, mut f: impl FnMut(bool) -> T, route: bool) -> f64 {
    let start = Instant::now();
    for _ in 0..repeats {
        black_box(f(black_box(route)));
    }
    start.elapsed().as_secs_f64() * 1e6 / repeats as f64
}
fn benchmark<T>(label: &str, repeats: usize, batches: usize, mut f: impl FnMut(bool) -> T) {
    black_box(f(false));
    black_box(f(true));
    let mut before = Vec::new();
    let mut after = Vec::new();
    let mut ratios = Vec::new();
    for b in 0..batches {
        let (old, new) = if b % 2 == 0 {
            let old = batch(repeats, &mut f, false);
            (old, batch(repeats, &mut f, true))
        } else {
            let new = batch(repeats, &mut f, true);
            (batch(repeats, &mut f, false), new)
        };
        before.push(old);
        after.push(new);
        ratios.push(old / new);
    }
    let old = median(&mut before);
    let new = median(&mut after);
    println!("  {label}: reference_us={old:.6} analytical_us={new:.6} median_ratio={:.4} paired_median_speedup={:.4} repeats={repeats} batches={batches}", old/new, median(&mut ratios));
}
fn fallback_check() {
    // The equality solution is (1.45238..., -0.45238...), so it cannot be
    // accepted on the simplex. The true constrained optimum is (1, 0).
    let x = vec![vec![1., -1., 0.], vec![-1., 1., 0.]];
    let y = vec![2., -2., 0.];
    let ridge = 0.2;
    let unconstrained = candidate(&x, &y, ridge).unwrap();
    assert!(unconstrained.iter().any(|w| *w < 0.));
    let (actual, fell_back) = analytical(&x, &y, ridge);
    let expected = reference::donor(&x, &y, ridge);
    assert!(fell_back);
    assert_eq!(actual, expected);
    assert!(maxdiff(&actual, &[1., 0.]) < 1e-12);
    println!("synthetic fallback: candidate={unconstrained:?}, returned={actual:?}, reference-identical=true");
}
fn load(path: &str) -> Vec<(i32, [f64; 4])> {
    let text = std::fs::read_to_string(path).expect("read freshly extracted panel.csv");
    let mut counties = BTreeMap::<i32, (i32, [f64; 4], [bool; 4])>::new();
    assert_eq!(
        text.lines().next(),
        Some("county,year,first_treat,lemp_times_2pow52")
    );
    for line in text.lines().skip(1) {
        let f: Vec<_> = line.split(',').collect();
        assert_eq!(f.len(), 4);
        let id = f[0].parse().unwrap();
        let year: i32 = f[1].parse().unwrap();
        let cohort = f[2].parse().unwrap();
        if (2003..=2006).contains(&year) {
            let c = counties.entry(id).or_insert((cohort, [0.; 4], [false; 4]));
            assert_eq!(c.0, cohort);
            let t = (year - 2003) as usize;
            assert!(!c.2[t]);
            let value: i128 = f[3].parse().unwrap();
            assert_eq!((value as f64) as i128, value);
            c.1[t] = value as f64 / 4503599627370496.0;
            c.2[t] = true;
        }
    }
    assert_eq!(counties.len(), 500);
    counties
        .into_values()
        .map(|(g, y, seen)| {
            assert!(seen.iter().all(|b| *b));
            (g, y)
        })
        .collect()
}

// Three dates, a continuum of pre paths approximated by fixed-seed draws,
// and a noiseless post equation. Full-support, well-conditioned stress case.
// Only N grows. The treatment effect 1/8 follows for ANY donor weights at
// the true time weights, so this checks extrapolation separately from speed.
fn scale_check(n: usize) {
    let mut seed = 469_u64;
    let mut draw = || {
        seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
        ((seed >> 11) as f64) / ((1u64 << 53) as f64) - 0.5
    };
    let post = |x: [f64; 3]| 0.25 + 0.2 * x[0] + 0.3 * x[1] + 0.5 * x[2];
    let mut donors = Vec::with_capacity(n);
    let mut mean = [0.; 3];
    for _ in 0..n {
        let level = 4. + draw();
        let x: [f64; 3] = std::array::from_fn(|_| level + draw());
        for j in 0..3 {
            mean[j] += x[j] / n as f64;
        }
        donors.push([x[0], x[1], x[2], post(x)]);
    }
    let y = [mean[0] - 0.01, mean[1] + 0.01, mean[2]];
    let data = Data {
        donors,
        treated: vec![[y[0], y[1], y[2], post(y) + 0.125]; 40],
    };
    let slow = fit(&data, false);
    let fast = fit(&data, true);
    let p = prepare(&data);
    let (tx, ty) = time_data(&data);
    let err = (fast.effect - 0.125).abs().max((slow.effect - 0.125).abs());
    let wd = maxdiff(&fast.w, &slow.w);
    let td = maxdiff(&fast.l, &[0.2, 0.3, 0.5]);
    let donor_gap = reference::fw_gap(&p.x, &p.yc, &fast.w, p.ridge).abs();
    let time_gap = reference::fw_gap(&tx, &ty, &fast.l, 0.).abs();
    println!("synthetic N={n} fallback={} max_effect_error={err:.3e} donor_weight_diff={wd:.3e} time_weight_error={td:.3e} donor_gap={donor_gap:.3e} time_gap={time_gap:.3e}",fast.fallback);
    assert!(
        !fast.fallback
            && err < 1e-9
            && wd < 1e-9
            && td < 1e-9
            && donor_gap < 1e-9
            && time_gap < 1e-7
    );
    benchmark("synthetic_full_fit", (10000 / n).max(1), 9, |route| {
        fit(black_box(&data), route)
    });
}

fn main() {
    let args: Vec<_> = std::env::args().collect();
    if args.get(1).map(String::as_str) == Some("--scale") {
        for n in [1_000, 10_000, 100_000] {
            scale_check(n);
        }
        return;
    }
    let path = args
        .get(1)
        .expect("usage: accelerated FRESH_PANEL.csv [repeats=50] [odd_batches=11]");
    let repeats: usize = args.get(2).map(|s| s.parse().unwrap()).unwrap_or(50);
    let batches: usize = args.get(3).map(|s| s.parse().unwrap()).unwrap_or(11);
    assert!(repeats > 0 && batches >= 3 && batches % 2 == 1);
    fallback_check();
    let counties = load(path);
    let prior: Vec<_> = include_str!("results.csv").lines().skip(1).collect();
    for (pool, label, count) in [
        (0, "never", 309),
        (1, "future2007", 131),
        (2, "combined", 440),
    ] {
        let data = Data {
            donors: counties
                .iter()
                .filter(|(g, _)| match pool {
                    0 => *g == 0,
                    1 => *g == 2007,
                    _ => *g == 0 || *g == 2007,
                })
                .map(|(_, y)| *y)
                .collect(),
            treated: counties
                .iter()
                .filter(|(g, _)| *g == 2006)
                .map(|(_, y)| *y)
                .collect(),
        };
        assert_eq!(data.donors.len(), count);
        let old = fit(&data, false);
        let new = fit(&data, true);
        assert!(!new.fallback);
        let p = prepare(&data);
        let (tx, ty) = time_data(&data);
        let obj_old = reference::obj(&p.x, &p.yc, &old.w, p.ridge);
        let obj_new = reference::obj(&p.x, &p.yc, &new.w, p.ridge);
        assert!(maxdiff(&old.w, &new.w) < 1e-10);
        assert_eq!(old.l, new.l);
        assert!((old.effect - new.effect).abs() < 1e-10);
        assert!((obj_old - obj_new).abs() < 1e-11);
        let saved: Vec<_> = prior
            .iter()
            .find(|line| line.starts_with(&format!("{label},")))
            .unwrap()
            .split(',')
            .collect();
        let saved_effect: f64 = saved[4].parse().unwrap();
        assert!((old.effect - saved_effect).abs() < 1e-10);
        assert!((p.ridge - saved[3].parse::<f64>().unwrap()).abs() < 1e-12);
        let saved_l: Vec<f64> = saved[13..16].iter().map(|s| s.parse().unwrap()).collect();
        assert!(maxdiff(&new.l, &saved_l) < 1e-10);
        let uniform = effect(&data, &p.y, &vec![1. / count as f64; count], &new.l);
        println!("{label}: donors={count} reference_effect={:.16e} analytical_effect={:.16e} prior_effect_error={:.3e} uniform_same_time={uniform:.16e} uniform_minus_sdid={:.16e}", old.effect, new.effect, new.effect-saved_effect, uniform-new.effect);
        println!("  donor_maxdiff={:.3e} objective_reference={obj_old:.16e} objective_analytical={obj_new:.16e} objective_diff={:.3e} time_weights={:?}", maxdiff(&old.w, &new.w), obj_new-obj_old, new.l);
        for (route, result) in [("reference", &old), ("analytical", &new)] {
            let ug = reference::fw_gap(&p.x, &p.yc, &result.w, p.ridge);
            let tg = reference::fw_gap(&tx, &ty, &result.l, 0.);
            let us = (result.w.iter().sum::<f64>() - 1.).abs();
            let ts = (result.l.iter().sum::<f64>() - 1.).abs();
            let umin = result.w.iter().copied().fold(f64::INFINITY, f64::min);
            let tmin = result.l.iter().copied().fold(f64::INFINITY, f64::min);
            assert!(
                ug.abs() < 1e-9
                    && tg.abs() < 1e-8
                    && us < 1e-9
                    && ts < 1e-9
                    && umin >= 0.
                    && tmin >= -1e-11
            );
            println!("  {route}: unit_gap={ug:.3e} time_gap={tg:.3e} unit_sum_error={us:.3e} time_sum_error={ts:.3e} unit_min={umin:.3e} time_min={tmin:.3e}");
        }
        repeated::run(&data, &p, &new.l, batches);
        benchmark("full_fit", repeats, batches, |fast| {
            fit(black_box(&data), fast)
        });
        benchmark("donor_only", repeats, batches, |fast| {
            if fast {
                analytical(black_box(&p.x), black_box(&p.yc), black_box(p.ridge)).0
            } else {
                reference::donor(black_box(&p.x), black_box(&p.yc), black_box(p.ridge))
            }
        });
    }
    println!("All fallback, reference, saved-result and numerical-optimality checks passed.");
}
