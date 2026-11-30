# Flusiobalkan research enrollment

## `KUS_join_flusiobalkan_research = yes`

- **Purpose:** enroll an eligible current Union member in
  `flusiobalkan_research` and inform foreign members through `KUS_event.111`.
- **Scope:** recipient country. Does not depend on ROOT or FROM for eligibility.
- **Inputs/defaults:** no parameters. Requires Together for Victory and either
  current tag KUS or membership in KUS's faction; otherwise does nothing.
- **Caller contract:** call after `KUS_joint_technology_board` is completed, or
  from that focus's completion reward. The helper deliberately does not test
  completion itself, so focus reward ordering cannot prevent the initial grant.
- **Outputs/side effects:** immediate research-group membership. Schedules the
  informational event for a non-KUS recipient after one hour; no cost, political
  change, persistent flag or additional modifier. The event rechecks membership.
- **Idempotence:** an existing member is skipped, including notification. A
  country that leaves the faction is removed by the existing sharing-group
  `available` condition and may be enrolled/notified again after rejoining.
- **Integration:** the initial focus visits the current faction once. The
  existing `KUS_sync_flusiobalkan_integration` member pass calls this helper after
  later scripted additions (invitations, pressure, reformed neighbors and
  occupation puppets). Native offer/join hooks cover FROM/ROOT respectively.
  The existing weekly sync is retained as reconciliation; no new pulse or world
  scan is introduced for recurring enrollment.

Example, after an actual scripted addition:

```hoi4
KUS = {
	add_to_faction = ROOT
	KUS_sync_flusiobalkan_integration = yes
}
```

The sync checks KUS's completed technology-board focus before enrolling members.
Reference contracts: local `Technology modding - Hearts of Iron 4 Wiki.md`,
Technology sharing groups, lines 447–457; installed native `00_on_actions.txt`,
`on_offer_join_faction` and `on_join_faction` scope comments.
