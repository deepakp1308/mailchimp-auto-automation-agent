# Persona Template — [Name]

**Journey name:** `Scrawler_[Persona]_[FlowType]`
**Archetype:** [Describe the target user persona]
**Objective:** [What the automation flow should achieve]

## Evidence (why this flow)

- [Link to research, VoC data, or strategic rationale]
- [Why this flow is relevant for testing]

## Playbook steps

| step_id | Stage | Action | Expected |
|---------|-------|--------|----------|
| custom_00_nav | 1 | [Navigate to create journey] | [Expected outcome] |
| custom_01_trigger | 2 | [Set up starting point] | [Expected trigger] |
| custom_02_step1 | 4 | [First content step] | [Expected content] |
| custom_03_delay | 3 | [Delay configuration] | [Expected delay] |
| custom_04_step2 | 4 | [Second content step] | [Expected content] |
| custom_05_review | 6 | Review; **do not Turn on** | Draft only |
| custom_06_save | 6 | Save | Draft in automations list |

## Email stubs

1. **Subject:** [First email subject line]
2. **Subject:** [Second email subject line]

## Watch-for

- [Known UX issues to probe for this persona]
- [Template catalog gaps]
- [Missing features or confusing UI]

## Notes

- Always use test audiences (tag prefix: `scrawler-`)
- Never activate flows — Draft only
- Log all findings to JSONL with the 8-stage taxonomy
