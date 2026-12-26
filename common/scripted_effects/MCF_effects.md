# MCF_effects.txt

- `MCF_found_ssu` (scope MCF): creates the Steel Steppes Union from faction_template_ssu. The global flag ssu_faces_roqualia marks that Roqualia was free at that time.
- `MCF_leave_ssu` (scope: a member): leaves the Union. A leader first hands it to KHA or another member, or ends it if it is alone.
- `MCF_dissolve_ssu` (any scope): runs once from on_weekly_ZZZ when MCF_ssu_outlived_roqualia holds. SLR joins the Socintern, the Unionstaat the KW (also from outside the Union), KHA stays, KUS is asked (KUS_event.112), every other member leaves with a chance of 50%.

    MCF_dissolve_ssu = yes
