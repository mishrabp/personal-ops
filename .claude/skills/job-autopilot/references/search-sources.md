# Search sources

Search each source in the profile's `search.sources` order. Within each source, search
title group 1 first. URL-encode keywords. Record how many candidates each board yields
for the summary.

| Source | URL pattern | Notes |
|---|---|---|
| LinkedIn | `https://www.linkedin.com/jobs/search/?keywords=<kw>&location=United%20States&f_TPR=r259200&f_WT=2` | `f_TPR=r259200` = past 72h, `f_WT=2` = remote. Don't add `f_AL=true` (Easy Apply only): it hides good matches that apply on the employer's site. Run a second search with `location=<metro>` and no `f_WT` for hybrid. Signed out, it shows a login wall after a few pages: pause and ask the user to sign in (SKILL.md section 0.5), skip only if they decline. |
| Dice | `https://www.dice.com/jobs?q=<kw>&location=United%20States&filters.postedDate=THREE&filters.workplaceTypes=Remote` | Easy Apply needs sign-in, and signed-out automated visits can get 403 Forbidden: sign in first (SKILL.md section 0.5). Search results lazy-load, so read `document.body.innerText` after a short wait. |
| Gmail alerts | Gmail connector (`mcp__claude_ai_Gmail__search_threads`), query e.g. `from:(jobalerts-noreply@linkedin.com OR jobs-noreply@linkedin.com OR dice.com) newer_than:3d` | Read only. Each alert lists several jobs: open each job link and judge it on its page (date, location, requirements). Record the board the link goes to as `source` (e.g. `LinkedIn (email alert)`). Skip if the connector isn't available. |
| Simplify | `https://simplify.jobs/jobs?q=<kw>&type=Full-Time&experience_level=Senior&location=country%7EUnited+States%7EUnited+States` | Results aren't sorted by date; check the "Updated · N days ago" label. Apply on the employer's ATS, not through Simplify. If it requires login, skip it. |
| Remote100K | `https://remote100k.com/remote-jobs/<category>` (devops, engineering, …) | Labels like `New`, `1d`, `3d` show age. Never subscribe or pay. |
| Built In | `https://builtin.com/jobs/remote?search=<kw>&country=USA&allLocations=true&daysSinceUpdated=3` and `https://builtin.com/jobs/<metro-slug>?search=<kw>&daysSinceUpdated=3` | Job cards: `[data-id="job-card"]`. Built In's own Apply button needs a login, so find the same posting on the company's career page or ATS (Greenhouse boards: `job-boards.greenhouse.io/<company>`; SmartRecruiters: `careers.smartrecruiters.com/<Company>`). |
| Google Jobs | `https://www.google.com/search?q=<kw>+remote+jobs&udm=8` | Often returns a CAPTCHA to automated browsers: pause for the user to solve it (SKILL.md section 0.5), then continue; a 429 means skip it this run. |

## Tips

- Confirm the posting date on the job page itself; boards often show "updated" dates.
- A posting listed in several countries (e.g. US, plus India copies) has separate ATS IDs.
  Pick the one whose location matches the profile.
- Read the application form's required questions **before** tailoring. Required
  "years of X" questions for skills not in `years_experience`, or yes/no questions the
  user can't truthfully answer yes to, make the job a skip. Checking first saves building
  files you won't use.
