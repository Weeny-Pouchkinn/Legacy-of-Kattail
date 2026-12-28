# MCF_effects.txt

- `MCF_found_ssu` (scope MCF): creates the Steel Steppes Union from faction_template_ssu. The global flag ssu_faces_roqualia marks that Roqualia was free at that time.
- `MCF_event.3` (MCF, from MCF_form_SSU): invites DOM and FSR with LOK_MCF.1, again every 30 days until both have answered (flag MCF_answered_ssu_invitation). Their AI always accepts. They wait while at war, except with Roqualia.
- `MCF_dissolve_ssu` (any scope): runs once from on_weekly_ZZZ when MCF_ssu_outlived_roqualia holds. Dismantles the Union for every member, news MCF_event.2. SLR goes on to the Socintern, the Unionstaat to the KW (also from outside the Union).

    MCF_dissolve_ssu = yes
