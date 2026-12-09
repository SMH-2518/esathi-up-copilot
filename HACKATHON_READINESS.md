# e-Sathi hackathon readiness

**Assessment on 9 December 2026. Demo readiness 8/10. Readiness to handle real citizen records 3/10.** These are engineering judgments. A jury ranking would require seeing the other entries and the judging rubric.

The clearest reason to watch this demo is the moment a citizen replaces one blurry income certificate, keeps the other five documents, and obtains a usable application pack. A chat answer is easy to demonstrate. Following the same person's evidence through eligibility, correction, a filled PDF and a verifiable receipt takes substantially more work. Show that journey early.

| Area | What works | What a judge can still challenge |
|---|---|---|
| Eligibility and guidance | A deterministic rule engine checks the household and scheme. Chat can explain a result and open the next action. Eleven schemes have distinct submission forms. | A passing demo case establishes that the implemented rule ran. A policy owner still needs to verify the rules, effective dates and exceptions for a real rollout. |
| Document checks | Progress follows backend milestones. Clean scholarship and pension specimens reach 100/100. Replacing a blurry certificate lets the applicant complete the scholarship audit. | The accuracy on real phone photos in poor light, handwriting and mixed scripts is unknown. Publish results on a representative, independently labeled sample. |
| Filing | A ready audit opens a prefilled review page in a new tab. Confirmation produces one reusable practice reference, and the page links to the department. Citizen PDFs omit the technical field-specification columns. | The citizen still completes the department's process. Live acceptance, status tracking and a government acknowledgement require an authorized integration. |
| Citizen experience | A Family ID entered on the home page leads to guided verification and chat. Saved photos can be recovered in another browser, and the speaker can see and edit interim text before sending. | Physical microphone behavior varies by browser and language. Some scheme and form labels use English. Observe first-time Hindi and Urdu users completing the task on their own phones. |
| Data protection | Short-lived signed JWTs scope the household session. A separate recovery code protects the encrypted photo folder. Access checks enforce expiry and the user can delete files. | The public demo OTP proves the sandbox flow only. Before handling real records, provide approved identity verification, review the retention and backup policy, and commission an independent security assessment. |
| Capacity | The service processes a single document audit at a time per worker. Other citizens can browse while scans queue. PostgreSQL preserves opted-in data across app instances. | A reliable simultaneous-user number on a 500 MB Render instance needs measurements. Record peak RSS, 95th-percentile wait and completion times, and failed audits with the deployed proxy and database. Local functional tests cannot establish capacity. |

## A 90-second demonstration

1. **0–15 seconds.** Enter `UP-FID-2026-881942` on the home page. Explain that the family is synthetic and use the displayed demo OTP.
2. **15–35 seconds.** Select Ramesh Kumar and ask what the scholarship needs. Open the missing-documents step and use the blurry scholarship specimen.
3. **35–55 seconds.** Let the audience see the progress bar and the named problem. Replace only the income certificate using the clean specimen. Allow extra time for OCR on a cold instance.
4. **55–75 seconds.** Open **Review submission form**, point to the applicant's filled details, confirm the sandbox filing and show the department destination.
5. **75–90 seconds.** Show the application PDF and scan the receipt QR. A QR generated on localhost opens on the presenting computer. For a separate phone, use a reachable deployment and verify the public URL before presenting.

If time is tight, use Harihar Ram in `UP-FID-2026-410285` for the ready pension route and the one-click pack. Save the voice demo and the eleven-scheme tour for questions.

## Verification

- The merged release passed 170 Python tests and eight JavaScript voice-guide tests. Coverage includes scheme-specific filing, receipt verification, JWT claims, family scoping, upload validation, saved-photo recovery, expiry and deletion.
- Local Chrome checks cover the home-to-chat route, saved chat selection, approved sandbox consent, both document outcomes and opening a separate filing tab. A phone-width browser exercised live transcript updates with simulated speech events. The tests used synthetic records and local OCR.
- A temporary PostgreSQL 16 instance exercised document save, reopen, expiry, removal and all eleven filing configurations. This run did not exercise the hosted Aiven connection or a Vercel-to-Render redeploy.
- A generated pension application and receipt each fitted one page. Their QR codes decoded from the rendered PDFs. The receipt regression test follows the decoded verification URL.
- Across the local Chrome walkthrough with four specimen audits, the Windows API process peaked at **447 MiB** of working set and finished at **269 MiB**. That exceeded a 400 MiB target. Render uses Linux and its container accounts for memory differently. Keep the OCR queue bounded and measure container memory under repeated concurrent uploads before promising capacity on 500 MB.

## The most valuable evidence to collect next

Have five first-time users try the blurry-certificate scenario on their own phones. Record how many complete it unaided, how long the correction takes, and where they ask for help. Then run a staging load test on the actual 500 MB configuration. Completion rate, measured latency and an honest filing boundary will answer more jury questions than another chat feature.
