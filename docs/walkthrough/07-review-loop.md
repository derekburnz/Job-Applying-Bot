# 7. The review loop

Agent file: `Kit/Agents/4 Review and Skills List.md`.

## One message per run

Everything only you can do lands on the Waiting On You sheet during a run, each item with a permanent number. Before adding one, an agent checks Standard Answers, the context file, the master list, Claude's memory and other jobs' notes, so a question you answered once is never asked again. Identical questions merge under one number.

At the end of the run you get one message in this shape:

```
Applied 4 of 6.
- Junior Backend Developer, Brightline Transit Labs (confirmation BTL-55102)

Answer these (reply in one message, like "1 yes, 2 $27/hour"):
1. "Do you have a valid driver's licence?" (Example Logistics, Example Freight)

Only you can do these (on the site; never send me passwords, codes or ID numbers):
3. Create an account on Example Bank's careers site: [link]
4. Finish the 45-minute coding assessment for Example Software: [link] (due Mar 15)

Review and submit: 5. Platform Engineer I at Example Health is filled in and open in your browser.

Skills I left off (reply like "6 yes, used it at work", "6 some, one course" or "6 no"):
6. Have you used Grafana? (Brightline Transit Labs, Example Cloud Co; learnable in about a week)
```

You answer in one line: `1 yes class G, 6 some, one dashboard at work`.

## Where each answer goes

| Answer | Saved to |
|---|---|
| A general fact (licence, languages, availability) | Standard Answers, replacing "Not answered yet" |
| A job-specific answer (pay for one role) | That job's notes.md |
| A form-only fact | Standard Answers under a form-only label, plus the never-mention list in Checker Rules.json |
| A Skill check | The Skill check answers table, then the master list (yes and some, with your framing) or "Skills I don't have" (no) |

Then the loop closes itself: unsent applications that asked for a skill you just confirmed go back to Tailoring for a rebuild, and parked jobs your answers unblocked go back to Applying. You don't have to say "now finish those".

## Why it matters

This is the part that makes the system get better every week. Each run teaches the master list something, the next run asks less and the documents get stronger without ever getting less true.

## Keeping facts in sync (Part B)

When you add a fact ("I finished my Linux certification"), Review and Skills List updates the master list first, then the context file, the bases, Standard Answers, Checker Rules.json and any unsent applications that repeat the old fact.

Next: [Interviews, inbox and outreach](08-interviews-inbox-outreach.md).
