# Filling application forms

## Field rules (all answers come from the profile)

- Name, email, phone, links: `identity`. Fix any old values pre-filled by LinkedIn or an
  autofill extension.
- Address fields: `identity.address`. A single free-text location field gets
  `identity.form_location`. City autocompletes: type the city, then click the matching
  suggestion.
- Work authorization / sponsorship / 18+ / clearance: `work_authorization`.
- "Previously employed by <company>?": Yes only if it's in
  `employment.previously_employed_by`. Contractors placed at a client through a vendor
  were not employees of the client.
- "Previously applied to <company>?": Yes only if the tracker already has a `submitted` row
  for that company (`tracker.py prior --company "<name>"` prints it); give that date and
  title.
- Notice period / start date: `employment.notice_period`; start date = today +
  `earliest_start_offset_days`.
- Pay: leave optional pay fields blank. If a number is required, use
  `employment.desired_pay`. If a range must be picked from a list, pick the one that starts
  at or contains that amount.
- Years of experience: only the `years_experience` table. A missing skill means skip the
  job.
- Education: `education`, exactly as written. Leave graduation year/month blank unless the
  field is required and blocks submission. Delete incomplete auto-parsed entries rather
  than inventing data.
- EEO / self-ID: `eeo`.
- Consent boxes: tick only the required ones (privacy notice, terms of the application).
  Never "select all"; leave SMS/marketing boxes unticked unless `consent` says otherwise
  or they're required.
- "How did you hear about us": the board where the job was found, or "Other".
- If the form parses the resume into experience entries, review every entry: each role
  must show the correct employer, title and dates from the source resume.

## Attaching files

Never click a "Choose file" / upload button with the mouse; that opens a native dialog
the browser tools can't control.

1. **Native upload tool (preferred).** Find the `input[type=file]` with `find` /
   `read_page`, then call the browser's upload tool with the local path:
   - Playwright MCP: `browser_file_upload` with the absolute path.
   - Claude in Chrome: `file_upload` with the element ref and a path the session can read.
   Confirm the file name then shows as attached.
2. **Inputs that appear only after a button click** (e.g. LinkedIn Easy Apply): before
   clicking, patch `HTMLInputElement.prototype.click` with the JavaScript tool so that for
   `type=file` it stores the element (appending it hidden to `document.body` if detached)
   instead of opening the picker. Trigger the button's `.click()`, find the captured
   input's ref, upload, then restore the original `click`.
3. **Fallback: base64 injection.**
   - Shell: `python3 <skill>/scripts/b64chunks.py "<pdf>"` prints the SHA-256 and the
     base64 split into chunks of about 12,000 characters.
   - Page: `window._b = "<chunk1>"`, then `window._b += "<chunkN>"` for each later chunk.
   - Decode and verify:
     ```js
     const bytes = Uint8Array.from(atob(window._b), c => c.charCodeAt(0));
     const h = [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))]
       .map(x => x.toString(16).padStart(2, '0')).join('');
     ```
     `h` must equal the SHA-256 from the shell. If it doesn't, rebuild once; if it still
     fails, skip the job and log `resume upload failed`.
   - Assign: find the right `input[type=file]` (search shadow roots recursively; avoid
     "autofill from resume" dropzones, which overwrite the form), then
     `const dt = new DataTransfer(); dt.items.add(new File([bytes], "<First Last> - Resume - <Role>.pdf", {type: "application/pdf"})); input.files = dt.files;`
     and dispatch bubbling, composed `change` and `input` events.
   - Confirm the file name shows as attached.
4. Never upload the user's files to any outside site or file host to work around an
   upload problem.

## Text inputs in shadow DOM / React forms

- Prefer clicking the field and typing; it fires the events frameworks listen for.
- With JavaScript, use the element's own prototype setter:
  `Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set.call(el, v)`.
  If that throws "Illegal invocation", walk up the prototype chain or fall back to
  click-and-type. Then dispatch bubbling, composed `input`, `change` and `blur` events.
- Dropdowns and autocompletes: type, wait, then click the matching option.

## Before the final submit

- Read back every field's value (JavaScript over all inputs, including shadow roots) and
  compare it against the profile.
- Re-run `tracker.py status`. Submit only if `remaining` ≥ 1.
- Click only the site's own submit button. Then confirm the success page or message
  before logging `submitted`.

## Site quirks

- **Lever: Submit does nothing.** If clicking "Submit application" leaves the form unchanged and the console shows
  "Pattern attribute value ... is not a valid regular expression", Lever's email-field pattern is crashing the
  page's check in current Chrome. Remove the `pattern` attribute from `input[name=email]` (the value itself stays
  as the profile gives it), then submit again; the hCaptcha then appears for the user (SKILL.md section 0.5).
  Lever's location box is an autocomplete: type the city slowly and pick the suggestion. If a disability answer is
  chosen, the signature name and date are required.
- **iCIMS: resume parse mislabels employers.** After the upload it fills work history from the resume, often with
  project or client names as the employer. Correct each entry to the real employer (client in brackets), as the
  profile and resume give it. Its yes/no questions are dropdowns that load options only when opened.
