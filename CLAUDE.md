@AGENTS.md
@agent_configuration/rules/hoi4-modding-guide.md

## Claude Code specifics

- This folder is the whole project. The universal-modder repo is not used for
  this mod; ignore its skills, `um` CLI and fal server.
- Search with Grep (path + glob) before opening anything; open large files with
  Read `offset`/`limit` around the match, never whole.
- Long Bash heredocs can fail to parse, and Bash collapses `\\` to `\` inside
  heredocs. Write scripts or big text blocks to the scratchpad with Write, then
  run or insert them from there.
- Edit keeps CRLF and the loc BOM. Write can produce LF: check new or
  rewritten files with `file` and convert them to CRLF.
- Auto-memory is invisible to the other agents working here. Durable project
  facts and rule changes go in the repo (AGENTS.md, `agent_configuration/memory/`),
  with auto-memory only pointing at them.
