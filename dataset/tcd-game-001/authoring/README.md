# Rubric authoring source

`定时在线宝箱.xmind` is the original human-authored rubric design source.

The structured scoring rules used by the task are transcribed into
`../tests/rubric.mmd`, compiled to `../tests/rubric.json`, and enforced by the
verifier.

- Edit the XMind file when revising the original design.
- Update `tests/rubric.mmd` after changing the design.
- Recompile `tests/rubric.json` and run the drift check before committing.

Files in this directory are authoring material. They are not copied into the
agent or verifier containers and are not an executable Oracle solution.
