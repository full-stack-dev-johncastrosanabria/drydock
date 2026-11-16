# Stack: <product>

## Components
Every row needs an exact version, the official page that states it, and the date you read that page.

| Component | Version | Official source | Consulted | End of support |
|---|---|---|---|---|
| <runtime> | <x.y.z> | <URL> | <YYYY-MM-DD> | <date or "not published"> |

## Development machine
<OS, CPU architecture, and what must be installed.>

## Deployment
- Target: <where it runs>
- Command: `<one explicit command the user runs>`
- Smoke check: `<command that proves the deployed product answers>`

No workflow deploys on a push to the base branch.

## Architecture
<Style, modules and their dependencies, where each kind of test lives.>

## Decisions
One ADR per decision in `docs/adr/`.
