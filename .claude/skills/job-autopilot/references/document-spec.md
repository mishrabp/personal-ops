# Document spec for build_docs.py

`build_docs.py` builds both PDFs with ReportLab's built-in Helvetica fonts: no embedded
fonts, small files (about 10–15 KB), and text that ATS parsers can read. Plain text only
in all fields; the script escapes `&`, `<` and `>`.

Filled-in models: `<skill>/examples/resume.sample.json` and `<skill>/examples/cover.sample.json`.

## Resume (`build_docs.py resume spec.json out.pdf`)

```json
{
  "title": "First Last - Resume - Role",
  "name": "FIRST LAST",
  "headline": "Role-specific headline | Key strength | Key strength",
  "contact": "City, ST • phone • email • linkedin.com/in/... • github.com/...",
  "summary": "Executive summary paragraph...",
  "competencies": [["Group label", "item · item · item"], ["...", "..."]],
  "experience": [
    {
      "employer": "Company (via Vendor)",
      "location": "City, ST",
      "roles": [
        {
          "title": "Role title",
          "dates": "Mon YYYY – Present",
          "blurb": "Optional one-line italic scope statement",
          "bullets": ["Accomplishment...", "..."]
        }
      ]
    }
  ],
  "education": ["Degree, School, Country", "..."],
  "certs": "Cert A · Cert B · Cert C"
}
```

Optional keys: `"sections_order"` (default
`["summary","competencies","experience","education","certs"]`) and `"body_size"` (default
9.3; keep it between 9 and 10.5).

## Cover letter (`build_docs.py cover spec.json out.pdf`)

```json
{
  "title": "First Last - Cover Letter - Company",
  "name": "First Last",
  "contact": "City, ST • phone • email • linkedin.com/in/...",
  "date": "Month D, YYYY",
  "to": ["Hiring Team", "Company"],
  "re": "Role title",
  "salutation": "Dear Company Hiring Team,",
  "paras": ["...", "...", "..."],
  "closing": "Sincerely,"
}
```

The script prints `pages=N bytes=M`. Resume: 2–3 pages. Cover letter: exactly 1.
