# Tailsbaden rebel generals

Call `TAI_generate_rebel_general = { ID = 4 }` once per new general in
the rebel country scope. IDs 1 to 3 belong to the Monarchist Front and
4 to 6 to the Purrgundian State. Each ID selects a unique character token
and generic Katzen military portrait. Use each only once per split.

The effect rolls one of four equally likely skill profiles and calls
`TAI_recruit_rebel_general` with ID, ATTACK, DEFENSE, PLANNING and LOGISTICS.
All inputs are required. The engine names and recruits one level 2 general.
Neither effect moves existing characters or changes TAI's roster.
