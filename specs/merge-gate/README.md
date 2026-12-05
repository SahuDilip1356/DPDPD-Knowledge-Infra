# Merge gate: how to turn it on, use it and turn it off

The why is in [intent.md](intent.md), the evals in [spec.md](spec.md).

## Turn it on (Dilip, once, after the workflow is on main)

Agents can't write repo settings, so run this in your own terminal:

```bash
SD_GH_GUARD=off gh api -X POST repos/SahuDilip1356/DPDPD-Knowledge-Infra/rulesets --input specs/merge-gate/ruleset.json
```

Or create it by hand in Settings → Rules → Rulesets with the same values:
- target: the default branch, enforcement active, no bypass list;
- block deletion and force pushes;
- require a pull request (0 approvals);
- require the status check `sd-review` from GitHub Actions.

## Use it

1. The review says Ship and you accept.
2. On the PR, comment `/ship` and the full 40-character head. The agent gives you the exact
   line to paste. A short sha is refused, because a look-alike commit could be pushed in
   between.
3. Within a minute the PR shows `sd-review` green, and the merge is open to you or the agent.

A wrong or old sha gets a reply naming the current head. Any new push needs a new review and
a new `/ship`.

## Turn it off

Settings → Rules → Rulesets → "main: sd-review gate" → Enforcement: Disabled. Or:

```bash
SD_GH_GUARD=off gh api repos/SahuDilip1356/DPDPD-Knowledge-Infra/rulesets --jq '.[]|{id,name}'
```

then `SD_GH_GUARD=off gh api -X DELETE repos/SahuDilip1356/DPDPD-Knowledge-Infra/rulesets/<id>`.
