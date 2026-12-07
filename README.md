# Creative Handoff Review

Review a creative asset handoff without opening or moving the assets. An editable campaign can look ready while one embedded soundtrack is only approved for archiving or expires before the proposed reuse ends.

## Run it

Python 3.10 or later; no packages or API keys.

```sh
python creative_handoff.py example-hold.json
python creative_handoff.py example-review.json
```

The fictional blocked campaign follows `campaign → video → music`. The soundtrack has an archive review and a short reuse review, neither of which covers the new full reuse window. It holds the campaign even though all files are marked present. The reviewed example supplies a matching soundtrack review for the entire window.

## Use your own records

- **Plan:** Choose `archive` or `reuse`, a recipient label, channel, market, date range, and the exact root assets. All dates are start-inclusive, end-exclusive calendar dates. Use short opaque labels, not names or information about individuals.
- **Asset:** Record the current revision, availability (`present`, `missing`, `unknown`), classification (`ordinary`, `restricted`, `unknown`) and any direct project dependencies. Classify first, and never include customer data, credentials, contracts, personal imagery or source files in the manifest. A restricted or unknown classification holds regardless of other checks.
- **Review:** After a responsible human checks the relevant evidence, record decision `allowed`, `denied` or `unknown`. Each asset requires a matching revision, operation, recipient, channel and market, and one allowance must cover the whole requested window. The tool does not combine shorter approvals. An exact-scope overlapping denial holds even if an allowance exists.
- **Result:** Each selected root gets a deterministic report with a shortest dependency path to each affected asset. Missing dependency records hold. Cycles are visited once per root so review does not hang. Unrelated assets do not affect the result. `REVIEW` means the metadata can go to a human reviewer, not permission to transfer or publish.

Exit codes: 0 = REVIEW, 2 = HOLD, 1 = invalid input. No file hashes, file content, rights documents, accounts or private company records are touched. The program cannot discover omitted dependencies, establish rights or approval, determine privacy rules, or guarantee successful handoff.

## Where it fits

Victoria’s Secret & Co.’s [SEC filing](https://www.sec.gov/Archives/edgar/data/1856437/000185643726000029/vsco-20261202.htm) is public context for why wind-down handoffs matter. It does not establish a transfer date, rights to any assets, or demand for this tool. No company asset is included or accessed.

[Adobe Experience Manager Assets](https://experienceleague.adobe.com/en/docs/experience-manager-cloud-service/content/assets/manage/drm) documents tracking asset licenses and expiration. [ResourceSpace](https://www.resourcespace.com/knowledge-base/user/resource-status-and-access) is an open-source asset manager with archive states and access controls; it is better suited to maintaining an ongoing catalog. This independent tool takes an explicit handoff scope and traces dependencies in a small local metadata inventory. The supplied fictional soundtrack fixture tests the archive-versus-reuse distinction; it is not a product benchmark or a replacement for asset management.

MIT · walker512
