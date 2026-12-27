# Exact verification on the supplied losslessly rescaled panel; Julia standard library only.
# Usage: julia check_exact.jl [panel.csv] [results.csv]
# The original objectives have a free, unpenalized intercept. All equalities and
# inequalities below use Rational{BigInt}, or its quadratic extension Q(sqrt(10)).
using Printf
const Rat = Rational{BigInt}
rat(n::Integer) = BigInt(n) // BigInt(1)

struct Q10
    a::Rat
    b::Rat
end
Q10(a::Integer) = Q10(rat(a), rat(0))
Q10(a::Rat) = Q10(a, rat(0))
Base.zero(::Type{Q10}) = Q10(0)
Base.one(::Type{Q10}) = Q10(1)
Base.zero(::Q10) = Q10(0)
Base.one(::Q10) = Q10(1)
Base.:+(x::Q10, y::Q10) = Q10(x.a+y.a, x.b+y.b)
Base.:-(x::Q10) = Q10(-x.a, -x.b)
Base.:-(x::Q10, y::Q10) = x + (-y)
Base.:*(x::Q10, y::Q10) = Q10(x.a*y.a+10*x.b*y.b, x.a*y.b+x.b*y.a)
function Base.:/(x::Q10, y::Q10)
    den = y.a*y.a-10*y.b*y.b
    @assert den != 0
    return x * Q10(y.a/den, -y.b/den)
end
Base.:(==)(x::Q10, y::Q10) = x.a == y.a && x.b == y.b
Base.iszero(x::Q10) = iszero(x.a) && iszero(x.b)
Base.:^(x::Q10, n::Integer) = n == 2 ? x*x : error("only squares needed")
# Opposing terms are compared by rational squares, with no floating tolerance.
function exactsign(x::Q10)
    iszero(x.a) && return sign(x.b)
    iszero(x.b) && return sign(x.a)
    sign(x.a) == sign(x.b) && return sign(x.a)
    return sign(x.a) * sign(x.a*x.a-10*x.b*x.b)
end
approx(x::Q10) = BigFloat(x.a) + BigFloat(x.b)*sqrt(BigFloat(10))
# BigFloat proposes endpoints only; exact field comparisons certify both bounds.
function enclosure(x::Q10; digits=12)
    scale = big(10)^digits
    n = floor(BigInt, approx(x)*BigFloat(scale))
    lo, hi = n//scale, (n+1)//scale
    @assert exactsign(x-Q10(lo)) >= 0 && exactsign(Q10(hi)-x) >= 0
    return lo, hi
end
function showbound(label, x::Q10)
    lo, hi = enclosure(x)
    @printf("  %s: [%.12f, %.12f]; exact sign=%d\n", label, Float64(lo), Float64(hi), exactsign(x))
    println("    certified rational endpoints: ", lo, " ; ", hi)
end

# Small exact Gauss-Jordan solve, returning nothing for singular systems.
function solve_exact(A::Matrix{T}, b::Vector{T}) where T
    n = length(b)
    M = hcat(copy(A), copy(b))
    for k in 1:n
        pivot = findfirst(i -> !iszero(M[i,k]), k:n)
        isnothing(pivot) && return nothing
        p = k + pivot - 1
        M[k,:], M[p,:] = copy(M[p,:]), copy(M[k,:])
        z = M[k,k]
        for j in k:n+1
            M[k,j] /= z
        end
        for i in 1:n
            i == k && continue
            z = M[i,k]
            for j in k:n+1
                M[i,j] -= z*M[k,j]
            end
        end
    end
    return M[:,n+1]
end

function read_panel(path)
    lines = readlines(path)
    names = split(lines[1], ',')
    col(name) = something(findfirst(==(name), names))
    ci, yi, fi, oi = col("county"), col("year"), col("first_treat"), col("lemp_times_2pow52")
    cohorts = Dict{Int,Int}()
    rows = Dict{Int,Dict{Int,BigInt}}()
    for line in lines[2:end]
        isempty(strip(line)) && continue
        fields = split(line, ',')
        c, year, cohort = parse(Int,fields[ci]), parse(Int,fields[yi]), parse(Int,fields[fi])
        @assert !haskey(cohorts,c) || cohorts[c] == cohort
        cohorts[c] = cohort
        2003 <= year <= 2006 || continue
        row = get!(rows,c,Dict{Int,BigInt}())
        @assert !haskey(row,year)
        row[year] = parse(BigInt,fields[oi])
    end
    for row in values(rows)
        @assert all(haskey(row,t) for t in 2003:2006)
    end
    return cohorts, rows
end
# Parse the displayed Rust decimal itself as an exact rational, including exponents.
function decimal_rational(text)
    parts = split(lowercase(text),'e')
    exponent = length(parts) == 2 ? parse(Int,parts[2]) : 0
    mantissa = parts[1]
    dot = findfirst(==('.'),mantissa)
    decimals = isnothing(dot) ? 0 : length(mantissa)-dot
    numerator = parse(BigInt,replace(mantissa,"."=>""))
    power = exponent-decimals
    return power >= 0 ? numerator*big(10)^power//big(1) : numerator//big(10)^(-power)
end

function read_results(path)
    lines = readlines(path)
    header = split(lines[1], ',')
    result = Dict{String,Dict{String,String}}()
    for line in lines[2:end]
        isempty(strip(line)) && continue
        f = split(line, ',')
        @assert length(f) == length(header)
        row = Dict(String(k)=>String(v) for (k,v) in zip(header,f))
        result[row["pool"]] = row
    end
    result
end

# Exhaust all seven faces, solving the equality-constrained rational KKT system.
function exact_time_fit(X::Matrix{Rat}, penalty::Rat=rat(0))
    @assert penalty >= 0
    n = size(X,1)
    means = [sum(X[:,t])/n for t in 1:4]
    tx = [X[i,t]-means[t] for i in 1:n, t in 1:3]
    ty = [X[i,4]-means[4] for i in 1:n]
    G = [sum(tx[i,j]*tx[i,k] for i in 1:n) + (j==k ? penalty : rat(0)) for j in 1:3, k in 1:3]
    h = [sum(tx[i,j]*ty[i] for i in 1:n) for j in 1:3]
    # Restricted Gram positive definiteness implies unique time weights.
    q11 = G[1,1]-2G[1,3]+G[3,3]
    q22 = G[2,2]-2G[2,3]+G[3,3]
    q12 = G[1,2]-G[1,3]-G[2,3]+G[3,3]
    @assert q11 > 0 && q11*q22-q12*q12 > 0
    for mask in 1:7
        support = [t for t in 1:3 if (mask & (1 << (t-1))) != 0]
        k = length(support)
        A = fill(rat(0),k+1,k+1)
        rhs = fill(rat(0),k+1)
        for j in 1:k
            rhs[j] = h[support[j]]
            for z in 1:k
                A[j,z] = G[support[j],support[z]]
            end
            A[j,k+1] = A[k+1,j] = rat(1)
        end
        rhs[k+1] = rat(1)
        answer = solve_exact(A,rhs)
        isnothing(answer) && continue
        l = fill(rat(0),3)
        l[support] = answer[1:k]
        all(v -> v >= 0,l) || continue
        intercept = means[4]-sum(l[t]*means[t] for t in 1:3)
        residual = [intercept+sum(l[t]*X[i,t] for t in 1:3)-X[i,4] for i in 1:n]
        @assert sum(residual) == 0 && sum(l) == 1
        g = [2*(sum(X[i,t]*residual[i] for i in 1:n)+penalty*l[t]) for t in 1:3]
        L = minimum(g)
        all(l[t] == 0 || g[t] == L for t in 1:3) || continue
        @assert sum(l[t]*g[t] for t in 1:3) == L
        return l, support
    end
    error("No exactly certified time face")
end

function verify_pool(label, ids, rows, treated, comparison)
    n = length(ids)
    X = [rows[c][year]//big(1) for c in ids, year in 2003:2006]
    y = [sum(rows[c][year] for c in treated)//big(length(treated)) for year in 2003:2006]
    differences = [X[i,t+1]-X[i,t] for i in 1:n for t in 1:2]
    center = sum(differences)/(2n)
    sigma2 = sum((d-center)^2 for d in differences)/(2n)
    ridge = Q10(rat(0),6sigma2)
    @assert exactsign(ridge) > 0
    xc = [X[i,t]-sum(X[i,1:3])/3 for i in 1:n, t in 1:3]
    crossmean = [sum(xc[:,t])/n for t in 1:3]
    Z = [xc[i,t]-crossmean[t] for i in 1:n, t in 1:3]
    target = [y[t]-sum(y[1:3])/3-crossmean[t] for t in 1:3]
    A = [Q10(sum(Z[i,j]*Z[i,k] for i in 1:n)) + (j == k ? ridge : Q10(0)) for j in 1:3, k in 1:3]
    d = solve_exact(A,Q10.(target))
    @assert !isnothing(d)
    w = [Q10(big(1)//big(n))+sum(Q10(Z[i,t])*d[t] for t in 1:3) for i in 1:n]
    @assert sum(w) == Q10(1) && all(exactsign(wi) > 0 for wi in w)
    synthetic = [sum(w[i]*Q10(X[i,t]) for i in 1:n) for t in 1:4]
    intercept = sum(Q10(y[t])-synthetic[t] for t in 1:3)/Q10(3)
    residual = [intercept+synthetic[t]-Q10(y[t]) for t in 1:3]
    @assert sum(residual) == Q10(0)
    gradient = [Q10(2)*(sum(Q10(X[i,t])*residual[t] for t in 1:3)+ridge*w[i]) for i in 1:n]
    @assert all(gi == gradient[1] for gi in gradient)
    @assert sum(w[i]*gradient[i] for i in 1:n) == gradient[1]
    # These are the exact contrasts for all three simplex vertices on the time axis.
    pure = [(Q10(y[4])-synthetic[4]-Q10(y[t])+synthetic[t])/Q10(big(2)^52) for t in 1:3]
    l, support = exact_time_fit(X)
    estimate = sum(Q10(l[t])*pure[t] for t in 1:3)
    println("POOL ",label,"; donors=",n,"; treated=",length(treated))
    println("  Exact donor simplex, strict positivity, original-intercept stationarity, and all gradient equalities: PASS")
    println("  Exact time simplex/KKT and restricted-Gram positive definiteness: PASS; active dates=",2002 .+ support)
    for t in 1:3
        showbound("pure time $(2002+t)",pure[t])
        showbound("time weight $(2002+t)",Q10(l[t]))
    end
    showbound("main SDID",estimate)
    # Hold fitted time weights fixed. A free intercept makes the unweighted
    # average donor residual exactly zero. Also check the boundary correction.
    btime = sum(X[i,4]-sum(l[t]*X[i,t] for t in 1:3) for i in 1:n)/n
    e = [btime + sum(l[t]*X[i,t] for t in 1:3)-X[i,4] for i in 1:n]
    @assert sum(e) == 0
    regression = Q10((y[4] - sum(l[t]*y[t] for t in 1:3) - btime)/big(2)^52)
    correction = estimate-regression
    showbound("time regression alone", regression)
    showbound("SDID minus time regression", correction)
    @assert correction == sum(w[i]*Q10(e[i]) for i in 1:n)/Q10(big(2)^52)
    g = [sum(e[i]*X[i,t] for i in 1:n) for t in 1:3]
    slack = g .- minimum(g)
    @assert all(l[t]*slack[t] == 0 for t in 1:3)
    @assert ridge*correction*Q10(big(2)^52) ==
        -sum(residual[t]*Q10(slack[t]) for t in 1:3)
    @assert (label == "future2007") == !iszero(correction)
    if all(t -> t > 0, l)
        @assert iszero(correction)
        println("  Verified exact cancellation with both supports full.")
    end
    # A single precomputed coefficient vector works for new targets provided
    # the design and ridge stay fixed and donor scores remain nonnegative.
    moment = [sum(Z[i,t]*e[i] for i in 1:n) for t in 1:3]
    adjoint = solve_exact(A, Q10.(moment))
    @assert !isnothing(adjoint)
    @assert correction == sum(adjoint[t]*Q10(target[t]) for t in 1:3)/Q10(big(2)^52)
    println("  Small-system prediction and signed boundary correction verified exactly.")
    # Footnote 3 of the open paper. Evaluate its exact objective separately.
    tiny, _ = exact_time_fit(X, n*sigma2/big(10)^12)
    with_ridge = sum(Q10(tiny[t])*pure[t] for t in 1:3)
    difference = with_ridge - estimate
    showbound("footnote 3 time ridge",with_ridge)
    @assert exactsign(Q10(big(1)//big(10)^12) - (exactsign(difference)<0 ? -difference : difference)) > 0
    @printf("  Time ridge change approximately %.4e, certified absolute difference below 1e-12\n",Float64(approx(difference)))
    order = sortperm(pure; lt=(a,b)->exactsign(a-b)<0)
    showbound("free-time lower",pure[order[1]])
    showbound("free-time upper",pure[order[end]])
    function compare(field, value::Q10)
        @assert haskey(comparison,field)
        rust = decimal_rational(comparison[field])
        error = value-Q10(rust)
        exactsign(error) < 0 && (error = -error)
        # This bound is checked exactly, not by the displayed floating approximation.
        @assert exactsign(Q10(big(1)//big(10)^10)-error) > 0 "$label $field comparison failed"
        @printf("  Rust %-16s absolute difference approximately %.3e; exact bound < 1e-10\n",
                field,Float64(approx(error)))
    end
    @assert parse(Int,comparison["donors"]) == n
    compare("sigma_squared",Q10(sigma2)/Q10(big(2)^104))
    compare("ridge",ridge/Q10(big(2)^104))
    compare("estimate",estimate)
    uniform = ((y[4]-sum(y[1:3])/3) -
        sum(X[i,4]-sum(X[i,1:3])/3 for i in 1:n)/n)/big(2)^52
    compare("uniform_did",Q10(uniform))
    for t in 1:3
        compare("time_$(2002+t)",Q10(l[t]))
    end
    compare("free_time_lower",pure[order[1]])
    compare("free_time_upper",pure[order[end]])
    expected_sign = label == "never" ? -1 : 1
    @assert all(exactsign(p) == expected_sign for p in pure)
    println("  Every feasible time-weight contrast has sign ",expected_sign,": PASS (convex combination of three exactly signed vertices)")
    return (estimate=estimate, lo=pure[order[1]], hi=pure[order[end]])
end

function main()
    setprecision(BigFloat,256)
    panel = length(ARGS) >= 1 ? ARGS[1] : "panel.csv"
    resultpath = length(ARGS) >= 2 ? ARGS[2] : joinpath(@__DIR__,"results.csv")
    cohorts, rows = read_panel(panel)
    treated = sort([c for c in keys(rows) if cohorts[c] == 2006])
    @assert length(treated) == 40
    comparisons = read_results(resultpath) # Header-based snapshot; extra columns are harmless.
    println("Exact arithmetic verification of source panel in exact units of 2^-52.")
    println("Q(sqrt(10)) unit ridge: 6sqrt(10)*sigma^2; pooled variance denominator 2N.")
    fits = Dict{String,NamedTuple}()
    for (label, allowed, count) in [("never",[0],309),("future2007",[2007],131),("combined",[0,2007],440)]
        ids = sort([c for c in keys(rows) if cohorts[c] in allowed])
        @assert length(ids) == count
        fits[label] = verify_pool(label,ids,rows,treated,comparisons[label])
    end
    low, high, middle = fits["never"], fits["future2007"], fits["combined"]
    @assert exactsign(middle.lo-low.hi)>0 && exactsign(high.lo-middle.hi)>0
    println("Common 2006 effect, unrestricted real potential outcomes, same drift tolerance")
    showbound("minimum tolerance for all fitted pools",(high.estimate-low.estimate)/Q10(2))
    showbound("common effect at minimum tolerance",(high.estimate+low.estimate)/Q10(2))
    showbound("minimum tolerance allowing arbitrary separate choices of time weights",(high.lo-low.hi)/Q10(2))
    showbound("minimum tolerance valid for all pools and all time weights",(high.hi-low.lo)/Q10(2))
    println("ALL EXACT CHECKS PASSED. Scope is the stored source outcomes. No sampling or causal validity claims.")
end
main()
