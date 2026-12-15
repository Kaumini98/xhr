# Final handover package

Everything below lives in the repository by the end of week 14. The package is complete
when another developer needs nothing from you to deploy, run, test and extend the system.

## Package checklist

- [ ] README: from a clean machine to the first reply in under 60 minutes
- [ ] Final handover document (outline below)
- [ ] Architecture document with current diagrams: system, data model, LangGraph graphs,
  anonymity data flow
- [ ] Runbook: start, stop, restart, back up, restore, rotate keys, roll back, the 10 most
  likely failures and their fixes
- [ ] All 8 phase handoff documents and phase test reports
- [ ] All session handoff notes
- [ ] Decision records with an index page
- [ ] Eval sets and the latest results, with model and prompt versions
- [ ] Privacy pack: privacy notice and consent text in 3 languages, retention schedule, data
  inventory, deletion procedure
- [ ] Security notes: database roles, access matrix by user role, list of secrets by name
  (never values)
- [ ] Cost model: per conversation, and per worker per month, from measured traces
- [ ] Pilot proposal and pilot checklist
- [ ] Known issues and backlog, in priority order
- [ ] Demo script and demo recording
- [ ] Access handed over: repository, Meta app, cloud accounts; your personal test keys revoked

## Final handover document outline

`docs/handoff/final/README.md`, 4 to 6 pages:

```markdown
# XHR: final handover
## 1. What XHR is and what it does today
## 2. System at a glance (diagram, components, where each lives in the repo)
## 3. How to install, run, test and demo
## 4. What is finished, by phase, with test and eval results
## 5. What is not finished: known issues, limits, backlog in priority order
## 6. The 10 decisions that shaped the system (linked records)
## 7. Operating it: runbook summary, monitoring, costs
## 8. Security and privacy summary
## 9. Before a real pilot: what must be true, who must agree
## 10. If I had 4 more weeks: what I would do next and why
## 11. Where to find everything (document map)
```
