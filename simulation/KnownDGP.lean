import Std

/-!
The conditional algebra behind the simulated finite-population demonstration.
`trendT` and `trendB` must be shared by the target and comparator (here, within
stratum). The comparator and target baseline contain no treatment effect.
This theorem does not establish those premises for an empirical application.
-/
namespace LeanDidSimulation

theorem clean_did_identity (alphaT alphaC trendT trendB tau : Int) :
    ((alphaT + trendT + tau) - (alphaT + trendB)) -
      ((alphaC + trendT) - (alphaC + trendB)) = tau := by
  omega

theorem contaminated_control_identity
    (alphaT alphaC trendT trendB tau controlEffectT controlEffectB : Int) :
    ((alphaT + trendT + tau) - (alphaT + trendB)) -
      ((alphaC + trendT + controlEffectT) -
       (alphaC + trendB + controlEffectB)) =
      tau - (controlEffectT - controlEffectB) := by
  omega

theorem differential_trend_identity
    (alphaT alphaC targetTrendT targetTrendB controlTrendT controlTrendB tau : Int) :
    ((alphaT + targetTrendT + tau) - (alphaT + targetTrendB)) -
      ((alphaC + controlTrendT) - (alphaC + controlTrendB)) =
      tau + ((targetTrendT - targetTrendB) - (controlTrendT - controlTrendB)) := by
  omega

#print axioms clean_did_identity
#print axioms contaminated_control_identity
#print axioms differential_trend_identity

end LeanDidSimulation
