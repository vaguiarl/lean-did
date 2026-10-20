import LeanDidPilot
open LeanDidPilot

/- Paper-derived coarse timing declaration: baseline survey, intervention, post survey.
   No data, anticipation truth, parallel trends, estimator or inference is certified. -/
def cardNJ : Cohort := { id := "NJ", adoption := some 1, observed := [0, 2] }
def cardPA : Cohort := { id := "PA", adoption := none, observed := [0, 2] }
theorem card_krueger_declared_structure : check cardNJ cardPA 0 2 0 = true := by decide
#print axioms card_krueger_declared_structure

/- The following calendars are synthetic, not extracted from any paper. -/
def cohort0 : Cohort := { id := "A_2013", adoption := (some 2013), observed := [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026] }
def cohort1 : Cohort := { id := "B_2015", adoption := (some 2015), observed := [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026] }
def cohort2 : Cohort := { id := "C_2017", adoption := (some 2017), observed := [2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026] }
def cohort3 : Cohort := { id := "D_2019", adoption := (some 2019), observed := [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026] }
def cohort4 : Cohort := { id := "E_2021", adoption := (some 2021), observed := [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026] }
def cohort5 : Cohort := { id := "F_2024", adoption := (some 2024), observed := [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026] }
def cohort6 : Cohort := { id := "N_never", adoption := none, observed := [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026] }
def cohort7 : Cohort := { id := "S_never_late_sample", adoption := none, observed := [2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026] }
def candidatePool : List Cohort := [cohort0, cohort1, cohort2, cohort3, cohort4, cohort5, cohort6, cohort7]
theorem plan_0_0 : discover cohort0 candidatePool 2011 2013 1 = [cohort1, cohort3, cohort4, cohort5, cohort6] := by decide
#print axioms plan_0_0
theorem plan_0_1 : discover cohort0 candidatePool 2011 2014 1 = [cohort3, cohort4, cohort5, cohort6] := by decide
#print axioms plan_0_1
theorem plan_0_2 : discover cohort0 candidatePool 2011 2015 1 = [cohort3, cohort4, cohort5, cohort6] := by decide
#print axioms plan_0_2
theorem plan_0_3 : discover cohort0 candidatePool 2011 2016 1 = [cohort3, cohort4, cohort5, cohort6] := by decide
#print axioms plan_0_3
theorem plan_0_4 : discover cohort0 candidatePool 2011 2017 1 = [cohort3, cohort4, cohort5, cohort6] := by decide
#print axioms plan_0_4
theorem plan_0_5 : discover cohort0 candidatePool 2011 2018 1 = [cohort4, cohort5, cohort6] := by decide
#print axioms plan_0_5
theorem plan_1_0 : discover cohort1 candidatePool 2013 2015 1 = [cohort2, cohort3, cohort4, cohort5, cohort6] := by decide
#print axioms plan_1_0
theorem plan_1_1 : discover cohort1 candidatePool 2013 2016 1 = [cohort3, cohort4, cohort5, cohort6] := by decide
#print axioms plan_1_1
theorem plan_1_2 : discover cohort1 candidatePool 2013 2017 1 = [cohort3, cohort4, cohort5, cohort6] := by decide
#print axioms plan_1_2
theorem plan_1_3 : discover cohort1 candidatePool 2013 2018 1 = [cohort4, cohort5, cohort6] := by decide
#print axioms plan_1_3
theorem plan_1_4 : discover cohort1 candidatePool 2013 2019 1 = [cohort4, cohort5, cohort6] := by decide
#print axioms plan_1_4
theorem plan_1_5 : discover cohort1 candidatePool 2013 2020 1 = [cohort5, cohort6] := by decide
#print axioms plan_1_5
theorem plan_2_0 : discover cohort2 candidatePool 2015 2017 1 = [cohort3, cohort4, cohort5, cohort6] := by decide
#print axioms plan_2_0
theorem plan_2_1 : discover cohort2 candidatePool 2015 2018 1 = [cohort4, cohort5, cohort6] := by decide
#print axioms plan_2_1
theorem plan_2_2 : discover cohort2 candidatePool 2015 2019 1 = [cohort4, cohort5, cohort6] := by decide
#print axioms plan_2_2
theorem plan_2_3 : discover cohort2 candidatePool 2015 2020 1 = [cohort5, cohort6] := by decide
#print axioms plan_2_3
theorem plan_2_4 : discover cohort2 candidatePool 2015 2021 1 = [cohort5, cohort6] := by decide
#print axioms plan_2_4
theorem plan_2_5 : discover cohort2 candidatePool 2015 2022 1 = [cohort5, cohort6] := by decide
#print axioms plan_2_5
theorem plan_3_0 : discover cohort3 candidatePool 2017 2019 1 = [cohort4, cohort5, cohort6, cohort7] := by decide
#print axioms plan_3_0
theorem plan_3_1 : discover cohort3 candidatePool 2017 2020 1 = [cohort5, cohort6, cohort7] := by decide
#print axioms plan_3_1
theorem plan_3_2 : discover cohort3 candidatePool 2017 2021 1 = [cohort5, cohort6, cohort7] := by decide
#print axioms plan_3_2
theorem plan_3_3 : discover cohort3 candidatePool 2017 2022 1 = [cohort5, cohort6, cohort7] := by decide
#print axioms plan_3_3
theorem plan_3_4 : discover cohort3 candidatePool 2017 2023 1 = [cohort6, cohort7] := by decide
#print axioms plan_3_4
theorem plan_3_5 : discover cohort3 candidatePool 2017 2024 1 = [cohort6, cohort7] := by decide
#print axioms plan_3_5
theorem plan_4_0 : discover cohort4 candidatePool 2019 2021 1 = [cohort5, cohort6, cohort7] := by decide
#print axioms plan_4_0
theorem plan_4_1 : discover cohort4 candidatePool 2019 2022 1 = [cohort5, cohort6, cohort7] := by decide
#print axioms plan_4_1
theorem plan_4_2 : discover cohort4 candidatePool 2019 2023 1 = [cohort6, cohort7] := by decide
#print axioms plan_4_2
theorem plan_4_3 : discover cohort4 candidatePool 2019 2024 1 = [cohort6, cohort7] := by decide
#print axioms plan_4_3
theorem plan_4_4 : discover cohort4 candidatePool 2019 2025 1 = [cohort6, cohort7] := by decide
#print axioms plan_4_4
theorem plan_4_5 : discover cohort4 candidatePool 2019 2026 1 = [cohort6, cohort7] := by decide
#print axioms plan_4_5
theorem plan_5_0 : discover cohort5 candidatePool 2022 2024 1 = [cohort6, cohort7] := by decide
#print axioms plan_5_0
theorem plan_5_1 : discover cohort5 candidatePool 2022 2025 1 = [cohort6, cohort7] := by decide
#print axioms plan_5_1
theorem plan_5_2 : discover cohort5 candidatePool 2022 2026 1 = [cohort6, cohort7] := by decide
#print axioms plan_5_2
theorem plan_5_3 : discover cohort5 candidatePool 2022 2027 1 = [] := by decide
#print axioms plan_5_3
theorem plan_5_4 : discover cohort5 candidatePool 2022 2028 1 = [] := by decide
#print axioms plan_5_4
theorem plan_5_5 : discover cohort5 candidatePool 2022 2029 1 = [] := by decide
#print axioms plan_5_5
theorem rejects_already_treated : check cohort0 cohort1 2011 2016 1 = false := by decide
theorem rejects_anticipating_control : check cohort0 cohort1 2011 2014 1 = false := by decide
theorem rejects_missing_control_baseline : check cohort0 cohort2 2011 2013 1 = false := by decide
theorem rejects_self_comparison : check cohort0 cohort0 2011 2013 1 = false := by decide
theorem rejects_unsafe_target_baseline : check cohort0 cohort6 2012 2013 1 = false := by decide
theorem rejects_negative_anticipation : check cohort0 cohort6 2011 2013 (-1) = false := by decide
theorem rejects_target_outside_observed : check cohort5 cohort6 2022 2029 1 = false := by decide
theorem never_treated_is_not_a_target : check cohort6 cohort7 2016 2018 1 = false := by decide
#print axioms rejects_already_treated
#print axioms rejects_anticipating_control
#print axioms rejects_missing_control_baseline
#print axioms rejects_self_comparison
#print axioms rejects_unsafe_target_baseline
#print axioms rejects_negative_anticipation
#print axioms rejects_target_outside_observed
#print axioms never_treated_is_not_a_target
