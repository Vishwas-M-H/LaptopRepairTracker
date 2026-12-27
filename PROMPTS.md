# Prompts and AI error log

AI tool: Claude (chat with code execution).

## Prompt used
"Make a report like the attached AI.docx for the topic Laptop Repair Service Tracker", with the problem statement (5 fields/features, statuses Received/Repairing/Delivered, rule "A device is delivered only after payment", validation, deliverables), the report format and the instruction sheet.

## Errors found in AI-generated code and fixes
| Problem (seen while running the app) | Fix |
|---|---|
| Empty fields showed "String should have at least 2 characters" | Frontend now shows "This field is required" |
| Payment rule message started with "Value error," | Prefix removed |
| Dashboard chart listed statuses alphabetically | Sorting disabled; workflow order kept |
