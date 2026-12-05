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

## Give agents their own GitHub account (Dilip, once)

The workflow counts `/ship` only from you. Agents run `gh` as a separate account, so
nothing an agent posts can mark a PR. About 15 minutes.

1. **Create the account.** Sign out of GitHub (or use a private window), sign up at
   github.com/signup with an email of yours that has no GitHub account yet; a Gmail
   `+agent` address works. Pick a username such as `sahudilip-agent`. GitHub allows one
   free machine account per person. Confirm the email GitHub sends, then turn on
   two-factor authentication for the account.
2. **Invite it.** As yourself: the repo's Settings → Collaborators → Add people → the agent
   username. Sign in as the agent and accept the invitation (from its email or
   github.com/notifications). It gets write access: push, open PRs, comment, merge once
   `sd-review` is green.
3. **Make its token.** As the agent: Settings → Developer settings → Personal access tokens
   → Tokens (classic) → Generate new token (classic). Note `sd agent gh`, expiry 90 days,
   scope `public_repo` only. Copy the token. A fine-grained token will not work: GitHub
   does not let one reach a repository the account only collaborates on.
4. **Store it in the Keychain**, in your own terminal (it asks for the token, so it never
   lands in shell history):

   ```bash
   security add-generic-password -s sd-agent-github -a sahudilip-agent -w
   ```

5. **Check it.** In a Claude session, ask the agent to run `gh api user --jq .login`. It
   should print the agent username. Your own terminal still prints yours.

What it does not cover: `git push` still uses your saved git login (a push cannot post a
comment), and an agent in Cursor or the terminal panel runs as the agent only if it marks
itself; T6 checks both, and the spec's AC12 lists every gap.

When the token expires, make a new one (step 3) and replace it: run
`security delete-generic-password -s sd-agent-github`, then step 4 again. To stop using
the agent account, delete that Keychain item: agents fall back to your login and say so.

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
