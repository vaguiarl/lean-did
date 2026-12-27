use std::collections::BTreeMap;
use std::fs;

fn dot(x: &[f64], y: &[f64]) -> f64 {
    x.iter().zip(y).map(|(a, b)| a * b).sum()
}
fn solve(mut a: Vec<Vec<f64>>, mut b: Vec<f64>) -> Option<Vec<f64>> {
    let n = b.len();
    for k in 0..n {
        let p = (k..n)
            .max_by(|&i, &j| a[i][k].abs().total_cmp(&a[j][k].abs()))
            .unwrap();
        if a[p][k].abs() < 1e-14 {
            return None;
        }
        a.swap(k, p);
        b.swap(k, p);
        let d = a[k][k];
        for j in k..n {
            a[k][j] /= d;
        }
        b[k] /= d;
        for i in 0..n {
            if i != k {
                let c = a[i][k];
                for j in k..n {
                    a[i][j] -= c * a[k][j];
                }
                b[i] -= c * b[k];
            }
        }
    }
    Some(b)
}
fn project(v: &[f64]) -> Vec<f64> {
    let mut u = v.to_vec();
    u.sort_by(|a, b| b.total_cmp(a));
    let mut sum = 0.;
    let mut theta = 0.;
    for (j, &x) in u.iter().enumerate() {
        sum += x;
        let t = (sum - 1.) / (j + 1) as f64;
        if x > t {
            theta = t;
        }
    }
    v.iter().map(|x| (x - theta).max(0.)).collect()
}
fn residual(x: &[Vec<f64>], y: &[f64], w: &[f64]) -> Vec<f64> {
    let mut r: Vec<f64> = y.iter().map(|a| -a).collect();
    for (col, &wi) in x.iter().zip(w) {
        for (rj, xj) in r.iter_mut().zip(col) {
            *rj += wi * xj;
        }
    }
    r
}
fn objective(x: &[Vec<f64>], y: &[f64], w: &[f64], ridge: f64) -> f64 {
    let r = residual(x, y, w);
    dot(&r, &r) + ridge * dot(w, w)
}
fn gradient(x: &[Vec<f64>], y: &[f64], w: &[f64], ridge: f64) -> Vec<f64> {
    let r = residual(x, y, w);
    x.iter()
        .zip(w)
        .map(|(c, wi)| 2. * (dot(c, &r) + ridge * wi))
        .collect()
}
fn gap(x: &[Vec<f64>], y: &[f64], w: &[f64], ridge: f64) -> f64 {
    let g = gradient(x, y, w, ridge);
    dot(w, &g) - g.iter().copied().fold(f64::INFINITY, f64::min)
}
fn projected(x: &[Vec<f64>], y: &[f64], ridge: f64, tol: f64) -> (Vec<f64>, usize) {
    let n = x.len();
    let l = 2. * (x.iter().map(|c| dot(c, c)).sum::<f64>() + ridge);
    let mut w = vec![1. / n as f64; n];
    let mut z = w.clone();
    let mut t: f64 = 1.;
    for iter in 0..2_000_000 {
        let g = gradient(x, y, &z, ridge);
        let mut next = project(&z.iter().zip(&g).map(|(a, b)| a - b / l).collect::<Vec<_>>());
        if objective(x, y, &next, ridge) > objective(x, y, &w, ridge) + 1e-18 {
            z = w.clone();
            t = 1.;
            let g = gradient(x, y, &z, ridge);
            next = project(&z.iter().zip(g).map(|(a, b)| a - b / l).collect::<Vec<_>>());
        }
        if iter % 10 == 0 && gap(x, y, &next, ridge) < tol {
            return (next, iter + 1);
        }
        let tn = (1. + (1. + 4. * t * t).sqrt()) / 2.;
        z = next
            .iter()
            .zip(&w)
            .map(|(a, b)| a + (t - 1.) / tn * (a - b))
            .collect();
        w = next;
        t = tn;
    }
    panic!("projected gradient failed to converge")
}
fn polish(x: &[Vec<f64>], y: &[f64], ridge: f64, w: &[f64]) -> Vec<f64> {
    let m = y.len();
    let support: Vec<usize> = w
        .iter()
        .enumerate()
        .filter(|(_, v)| **v > 1e-9)
        .map(|(i, _)| i)
        .collect();
    let mut a = vec![vec![0.; m + 1]; m + 1];
    let mut b = vec![0.; m + 1];
    for j in 0..m {
        a[j][j] = ridge;
        b[j] = -ridge * y[j];
    }
    b[m] = ridge;
    for &i in &support {
        for j in 0..m {
            for k in 0..m {
                a[j][k] += x[i][j] * x[i][k];
            }
            a[j][m] -= x[i][j];
            a[m][j] -= x[i][j];
        }
        a[m][m] += 1.;
    }
    let z = solve(a, b).expect("unit support KKT system singular");
    let mut ans = vec![0.; w.len()];
    for &i in &support {
        ans[i] = (z[m] - dot(&x[i], &z[..m])) / ridge;
    }
    assert!(ans.iter().all(|&a| a >= -1e-10));
    assert!((ans.iter().sum::<f64>() - 1.).abs() < 1e-9);
    assert!(gap(x, y, &ans, ridge).abs() < 1e-9);
    ans
}
fn time_faces(x: &[Vec<f64>], y: &[f64]) -> Vec<f64> {
    let n = x.len();
    let mut best = None;
    let mut best_obj = f64::INFINITY;
    for mask in 1..(1 << n) {
        let s: Vec<usize> = (0..n).filter(|i| mask & (1 << i) != 0).collect();
        let k = s.len();
        let mut a = vec![vec![0.; k + 1]; k + 1];
        let mut b = vec![0.; k + 1];
        b[k] = 1.;
        for j in 0..k {
            for h in 0..k {
                a[j][h] = dot(&x[s[j]], &x[s[h]]);
            }
            a[j][k] = 1.;
            a[k][j] = 1.;
            b[j] = dot(&x[s[j]], y);
        }
        if let Some(z) = solve(a, b) {
            if z[..k].iter().all(|&v| v >= -1e-11) {
                let mut w = vec![0.; n];
                for j in 0..k {
                    w[s[j]] = z[j];
                }
                let obj = objective(x, y, &w, 0.);
                if obj < best_obj {
                    best_obj = obj;
                    best = Some(w);
                }
            }
        }
    }
    let w = best.expect("no time simplex face solution");
    assert!(gap(x, y, &w, 0.).abs() < 1e-8);
    w
}
fn center(v: &[f64]) -> Vec<f64> {
    let m = v.iter().sum::<f64>() / v.len() as f64;
    v.iter().map(|x| x - m).collect()
}
#[derive(Clone)]
struct County {
    id: i32,
    y_int: [i128; 4],
    cohort: i32,
    y: [f64; 4],
    seen: [bool; 4],
}
fn main() {
    let args: Vec<String> = std::env::args().collect();
    let path = args
        .get(1)
        .map(String::as_str)
        .unwrap_or("panel.csv");
    let text = fs::read_to_string(path).expect("read input CSV");
    let mut counties = BTreeMap::<i32, County>::new();
    for line in text.lines().skip(1) {
        let f: Vec<&str> = line.split(',').collect();
        let id = f[0].parse().unwrap();
        let year: i32 = f[1].parse().unwrap();
        let cohort = f[2].parse().unwrap();
        if (2003..=2006).contains(&year) {
            let c = counties.entry(id).or_insert(County {
                id,
                y_int: [0; 4],
                cohort,
                y: [0.; 4],
                seen: [false; 4],
            });
            assert_eq!(c.cohort, cohort);
            let t = (year - 2003) as usize;
            assert!(!c.seen[t]);
            c.y_int[t] = f[3].parse::<i128>().unwrap();
            assert_eq!((c.y_int[t] as f64) as i128, c.y_int[t]);
            c.y[t] = c.y_int[t] as f64 / 4503599627370496.0;
            c.seen[t] = true;
        }
    }
    assert!(counties.values().all(|c| c.seen.iter().all(|&b| b)));
    let treated: Vec<_> = counties.values().filter(|c| c.cohort == 2006).collect();
    assert_eq!(treated.len(), 40);
    let mut y = [0.; 4];
    for c in &treated {
        for t in 0..4 {
            y[t] += c.y[t] / 40.;
        }
    }
    let mut csv=String::from("pool,donors,sigma_squared,ridge,estimate,uniform_did,unit_gap,time_gap,unit_sum_error,unit_min,time_sum_error,time_min,unit_ess,time_2003,time_2004,time_2005,pre_gap_min,pre_gap_max,pre_gap_range,time_restricted_min_eigenvalue,unit_route_maxdiff,unit_iterations,time_route_maxdiff,free_time_lower,free_time_upper,rank_anchor,rank_donor1,rank_donor2,rank_determinant_integer\n");
    for (label, pool, count) in [
        ("never", 0, 309),
        ("future2007", 1, 131),
        ("combined", 2, 440),
    ] {
        let donors: Vec<_> = counties
            .values()
            .filter(|c| {
                if pool == 0 {
                    c.cohort == 0
                } else if pool == 1 {
                    c.cohort == 2007
                } else {
                    c.cohort == 0 || c.cohort == 2007
                }
            })
            .collect();
        assert_eq!(donors.len(), count);
        let n = donors.len();
        // Exact arithmetic rank witness on exactly exported source values. Subtracting a common donor
        // eliminates the profiled intercept; differencing against 2005 restricts to sum-zero
        // time-weight directions. A nonzero 2x2 minor establishes positive curvature.
        let anchor = donors[0];
        let vector = |c: &County| -> [i128; 2] {
            [
                c.y_int[0] - c.y_int[2] - (anchor.y_int[0] - anchor.y_int[2]),
                c.y_int[1] - c.y_int[2] - (anchor.y_int[1] - anchor.y_int[2]),
            ]
        };
        let mut witness = None;
        'rank_search: for i in 1..n {
            for j in (i + 1)..n {
                let a = vector(donors[i]);
                let b = vector(donors[j]);
                let det = a[0]
                    .checked_mul(b[1])
                    .unwrap()
                    .checked_sub(a[1].checked_mul(b[0]).unwrap())
                    .unwrap();
                if det != 0 {
                    witness = Some((donors[i].id, donors[j].id, det));
                    break 'rank_search;
                }
            }
        }
        let (rank1, rank2, rank_det) = witness.expect("exact time-rank witness absent");
        let anchor_id = anchor.id;
        let differences: Vec<f64> = donors
            .iter()
            .flat_map(|c| [c.y[1] - c.y[0], c.y[2] - c.y[1]])
            .collect();
        let dm = differences.iter().sum::<f64>() / differences.len() as f64;
        let sigma =
            differences.iter().map(|d| (d - dm).powi(2)).sum::<f64>() / differences.len() as f64;
        let ridge = 40f64.sqrt() * sigma * 3.;
        assert!(ridge > 0.);
        let x: Vec<Vec<f64>> = donors.iter().map(|c| center(&c.y[..3])).collect();
        let yc = center(&y[..3]);
        let (wp, it) = projected(&x, &yc, ridge, 1e-13);
        let w = polish(&x, &yc, ridge, &wp);
        let route_diff = w
            .iter()
            .zip(&wp)
            .map(|(a, b)| (a - b).abs())
            .fold(0., f64::max);
        assert!((objective(&x, &yc, &w, ridge) - objective(&x, &yc, &wp, ridge)).abs() < 1e-11);
        let tx: Vec<Vec<f64>> = (0..3)
            .map(|t| center(&donors.iter().map(|c| c.y[t]).collect::<Vec<_>>()))
            .collect();
        let ty = center(&donors.iter().map(|c| c.y[3]).collect::<Vec<_>>());
        let l = time_faces(&tx, &ty);
        // Independent time route uses differences from the last pre column, avoiding a large
        // common column in the Lipschitz bound while leaving the simplex objective unchanged.
        let tx2: Vec<Vec<f64>> = tx
            .iter()
            .map(|c| c.iter().zip(&tx[2]).map(|(a, b)| a - b).collect())
            .collect();
        let ty2: Vec<f64> = ty.iter().zip(&tx[2]).map(|(a, b)| a - b).collect();
        let (lp, _) = projected(&tx2, &ty2, 0., 1e-13);
        let time_diff = l
            .iter()
            .zip(&lp)
            .map(|(a, b)| (a - b).abs())
            .fold(0., f64::max);
        assert!(time_diff < 1e-6);
        let aa = dot(&tx2[0], &tx2[0]);
        let bb = dot(&tx2[0], &tx2[1]);
        let cc = dot(&tx2[1], &tx2[1]);
        let eig = ((aa + cc) - ((aa - cc).powi(2) + 4. * bb * bb).sqrt()) / 2.;
        assert!(eig > 1e-10);
        let mut synthetic = [0.; 4];
        for (c, wi) in donors.iter().zip(&w) {
            for t in 0..4 {
                synthetic[t] += wi * c.y[t];
            }
        }
        let estimate =
            (y[3] - synthetic[3]) - (0..3).map(|t| l[t] * (y[t] - synthetic[t])).sum::<f64>();
        let did = (y[3] - y[..3].iter().sum::<f64>() / 3.)
            - donors
                .iter()
                .map(|c| c.y[3] - c.y[..3].iter().sum::<f64>() / 3.)
                .sum::<f64>()
                / n as f64;
        let gaps: Vec<f64> = (0..3).map(|t| y[t] - synthetic[t]).collect();
        let gmin = gaps.iter().copied().fold(f64::INFINITY, f64::min);
        let gmax = gaps.iter().copied().fold(f64::NEG_INFINITY, f64::max);
        let free_lower = (y[3] - synthetic[3]) - gmax;
        let free_upper = (y[3] - synthetic[3]) - gmin;
        assert!(estimate >= free_lower - 1e-12 && estimate <= free_upper + 1e-12);
        let ug = gap(&x, &yc, &w, ridge);
        let tg = gap(&tx, &ty, &l, 0.);
        let us = (w.iter().sum::<f64>() - 1.).abs();
        let ts = (l.iter().sum::<f64>() - 1.).abs();
        let umin = w.iter().copied().fold(f64::INFINITY, f64::min);
        let tmin = l.iter().copied().fold(f64::INFINITY, f64::min);
        let ess = 1. / dot(&w, &w);
        csv.push_str(&format!("{label},{n},{sigma:.17e},{ridge:.17e},{estimate:.17e},{did:.17e},{ug:.17e},{tg:.17e},{us:.17e},{umin:.17e},{ts:.17e},{tmin:.17e},{ess:.17e},{:.17e},{:.17e},{:.17e},{gmin:.17e},{gmax:.17e},{:.17e},{eig:.17e},{route_diff:.17e},{it},{time_diff:.17e},{free_lower:.17e},{free_upper:.17e},{anchor_id},{rank1},{rank2},{rank_det}\n",l[0],l[1],l[2],gmax-gmin));
        println!("{label}: donors={n}; SDID={estimate:.10}; uniform DiD={did:.10}; ESS={ess:.5}; time weights={l:.10?}; sigma²={sigma:.10e}; ridge={ridge:.10e}\n  full gradient gaps unit={ug:.3e}, time={tg:.3e}; simplex sum errors {us:.3e}/{ts:.3e}, minima {umin:.3e}/{tmin:.3e}\n  donor pre gap min={gmin:.10}, max={gmax:.10}, range={:.3e}; time restricted Gram min eigenvalue={eig:.6e}\n  independent route max weight errors unit={route_diff:.3e}, time={time_diff:.3e}; unit iterations={it}\n  free-time endpoints=[{free_lower:.10}, {free_upper:.10}] (other time weights need not minimize the time fit)\n  exact source-data rank witness: anchor={anchor_id}, donor1={rank1}, donor2={rank2}, determinant={rank_det}",gmax-gmin);
    }
    fs::write("results.csv", csv).unwrap();
    println!(
        "All population, balance, feasibility, optimality and independent-route assertions passed."
    );
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn unit_ridge_closed_form_and_full_gradient() {
        let x = vec![vec![1., 0.], vec![0., 1.]];
        let y = vec![0.8, 0.2];
        let (w, _) = projected(&x, &y, 0.5, 1e-13);
        let w = polish(&x, &y, 0.5, &w);
        assert!((w[0] - 0.7).abs() < 1e-12 && (w[1] - 0.3).abs() < 1e-12);
        let p = vec![0.3, 0.7];
        let g = gradient(&x, &y, &p, 0.5);
        let h = 1e-6;
        for i in 0..2 {
            let mut plus = p.clone();
            let mut minus = p.clone();
            plus[i] += h;
            minus[i] -= h;
            let fd = (objective(&x, &y, &plus, 0.5) - objective(&x, &y, &minus, 0.5)) / (2. * h);
            assert!((fd - g[i]).abs() < 1e-8);
        }
    }
    #[test]
    fn time_faces_interior_and_boundary() {
        let x = vec![vec![1., 0.], vec![0., 1.], vec![0., 0.]];
        let w = time_faces(&x, &[0.2, 0.3]);
        for (a, b) in w.iter().zip([0.2, 0.3, 0.5]) {
            assert!((a - b).abs() < 1e-12);
        }
        let w = time_faces(&x, &[1.4, -0.2]);
        assert_eq!(w, vec![1., 0., 0.]);
    }
    #[test]
    fn simplex_projection_known_solution() {
        assert_eq!(project(&[2., 0., -2.]), vec![1., 0., 0.]);
        assert_eq!(project(&[0., 0.]), vec![0.5, 0.5]);
    }
}
