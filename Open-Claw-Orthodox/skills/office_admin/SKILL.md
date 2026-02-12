---
name: Office Admin (Level 5)
description: Automate back-office tasks like invoices, Excel sheets, and Word docs.
---

# Office Admin Skill

## Goal
Automate administrative overhead: invoices, financial reports, and proposals.

## Tools
- **Microsoft Office Skills**: Excel, Word, PowerPoint (via GitHub import or MCP).
- **Office Viewer**: Anti-Gravity extension for previewing files.

## Workflows

### 1. Invoice Generation
**Trigger**: "Create an invoice for [Client Name] for [Amount]."
1.  **Data Retrieval**:
    -   Anti-Gravity pulls your bank details (from `brand_guidelines.md` or secure storage).
    -   Calculates totals, taxes, and dates.
2.  **Formatting**:
    -   Applies the "Monzo Monzo Bank" format (or your standard).
    -   Inserts the logo from `brand_guidelines.md` (Level 2/Header).
3.  **Output**: Generates a PDF or Word doc.

### 2. Financial Reporting (Excel)
**Trigger**: "Generate a Q1 Revenue Report for [Company]."
1.  **Structure**:
    -   Creates columns: Date, Item, Category, Amount, Tax, Total.
    -   Fills with real or placeholder data as requested.
2.  **Branding**:
    -   Applies corporate colors to headers (referencing `brand_guidelines.md` hex codes).
3.  **Analysis**:
    -   Adds formulas for formatting (Sum, Average, YoY Growth).

## SOPs
- **Review**: Always use the "Office Viewer" to preview before sending.
- **Templating**: "Save this layout as the 'Standard Monthly Report' SOP."
