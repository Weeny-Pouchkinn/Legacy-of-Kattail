# Corner popups

Status: implemented 2027-01-01 (Claude), static checks only. Documentation: common/scripted_effects/lok_toast_effects.md.

User decisions: popups replace the space event windows. Colony upgrades get one. Colonies lost and cancelled
transports keep their event window. Same lifetime as vanilla. Weekly compliance coring only. One nuclear report
per enemy nation. Same place and look as the vanilla popups, overlapping them.

The vanilla ones cannot be created from script: hoi4.exe fills them from its own classes (LegacyMessagePopUp,
ExternallyCompletedFocus, IdeaExpired) and effects_documentation.md has no effect for it. Lifetime is
NGame.INFO_MESSAGE_TIMEOUT_DAYS = 3. Expiring spirits need nothing: the base game already shows "Idea expired".

The user confirmed the look in game on 2027-01-01, but every popup closed after one hour. game.log showed
lok_toast.1 running 72 times in that hour: an event that reschedules itself with hours = 1 fires again at once.
It now runs every 12 hours, 6 times per popup: the user does not want events every hour or two. Retest pending.

## To confirm in game

Run the debug decision "Test the Corner Popups".

- Do popups last 3 days? The "lok_toast tick" lines in logs/game.log should be about 12 hours
  apart. Remove the log once confirmed.
- Do left and right click work while paused?
