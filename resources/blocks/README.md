# resources/blocks

Put the firm's block library here: one DWG per service, or one DWG per block, with names that say what the symbol is.

The agent uses these blocks first. If a symbol is missing, it copies one from a reference project and asks before doing so. If neither has one, it draws a simple new symbol and marks it "NEW SYMBOL" in the legend and the report.

Until this folder has blocks, the agent will keep inventing symbols, so fill it early.

Not committed to GitHub by default. `.gitignore` blocks this folder and every DWG file. If the firm agrees to share the library through the repo, add `!resources/blocks/*.dwg` at the end of `.gitignore`.
