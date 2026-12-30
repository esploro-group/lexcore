# Jurisdiction register

This register lists, for each G20 member and for Singapore, Hong Kong, the UAE and New Zealand, the official
sources and instruments that lexcore could pin and formalise. It covers the nine domains Esploro's work touches. It
plans work only: nothing here is pinned text, and nothing here is legal advice. Pinned text enters the repository
through `python -m lexcore.ingest` and `corpus/` (see [AGENTS.md](../AGENTS.md)), never through this directory.

One file per jurisdiction: `register/<code>.yml` (ISO 3166-1 alpha-2; `eu` for the European Union; `au-union` for the
African Union). The register was compiled on 2026-12-16. Every instrument carries `as_at: "2026-12"`. New Zealand
(`nz.yml`, added 2026-12-23) is outside the G20; like Singapore, Hong Kong and the UAE, it is in the register by the
owner's decision.

## How to read an entry

| Field | Meaning |
|---|---|
| `verified: opened` | We fetched the official page or file in 2026-12 and it matched the instrument (title, or the text itself). For some entries the official file was opened by another official route, such as the e-Gov API, EU Cellar, the Justice Canada XML, the DATA.GOV.HK XML or the Federal Register API. The notes say which. |
| `verified: seen` | The official URL turned up in search results on the official domain, or the page loaded but only as a JavaScript shell we could not read. Not opened. |
| `verified: unverified` | Taken from background knowledge. The URL is usually the regulator's home or listing page, and the notes say "to pin" or "to confirm". Treat titles, numbers and dates in these entries as leads to check. |
| `text_licence.verbatim_storage_ok` | Whether the source's licence or law lets lexcore commit verbatim text in a public repository. `yes` maps to `store_text: true` in the corpus and `no` or `unclear` maps to `store_text: false` (hash-only). |
| `formalisation_value` | `high` means enumerated conditions, thresholds and exceptions. `low` means principles or outcomes. |
| `priority` | The roadmap tier: 1, 2 or 3 (see the roadmap below). |

Some files add fields: `eu_member` and `eu_layer` (France, Germany, Italy), `au_member` (South Africa),
`record_only` (Russia), `regional_organisation` and `no_financial_regulator` (African Union), `note` inside
`official_english`, and `english_url` and `english_authoritative` on individual instruments (Japan).

Domain keys: `ai` = AI and model risk; `outsourcing` = outsourcing and third-party/ICT risk; `resilience` =
operational resilience and incident reporting; `data` = data protection and automated decisions; `consumer` =
consumer protection and financial promotion; `securities` = offerings, resale and market access; `crypto`;
`aml` = AML/KYC; `accountability` = accountability regimes.

## Coverage

The columns show the number of instruments tagged with each domain. An instrument can carry several domains, so the
domain counts add up to more than the total.

| Jurisdiction | Code | Tier | AI/model | Outsourcing/ICT | Op-res/incidents | Data/ADM | Consumer/finprom | Securities | Crypto | AML/KYC | Accountability | Total | Opened / seen / unverified | Store text |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| European Union | `eu` | 1 | 4 | 4 | 1 | 3 | 7 | 7 | 3 | 2 | 1 | 16 | 15 / 1 / 0 | yes |
| India | `in` | 1 | 2 | 2 | 2 | 3 | 2 | 2 | 1 | 2 | 1 | 11 | 4 / 4 / 3 | yes |
| Singapore | `sg` | 1 | 1 | 3 | 2 | 1 | 3 | 1 | 3 | 3 | 1 | 10 | 5 / 1 / 4 | yes |
| United Kingdom | `gb` | 1 | 2 | 3 | 3 | 2 | 4 | 3 | 5 | 1 | 2 | 14 | 9 / 5 / 0 | yes |
| United States | `us` | 1 | 2 | 1 | 1 | 2 | 6 | 12 | 1 | 2 | - | 20 | 17 / 3 / 0 | yes |
| Australia | `au` | 2 | 2 | 2 | 3 | 1 | 4 | 1 | 5 | 2 | 1 | 12 | 11 / 0 / 1 | yes |
| Canada | `ca` | 2 | 1 | 3 | 3 | 1 | 1 | 1 | 2 | 2 | 2 | 11 | 10 / 0 / 1 | yes |
| France | `fr` | 2 | 3 | 1 | 2 | 1 | 3 | 2 | 4 | 1 | 2 | 8 | 0 / 3 / 5 | yes |
| Germany | `de` | 2 | 3 | 4 | 5 | 1 | 2 | 3 | 2 | 1 | 2 | 11 | 7 / 3 / 1 | yes |
| Hong Kong SAR, China | `hk` | 2 | 1 | 3 | 2 | 1 | 4 | 3 | 4 | 2 | 3 | 11 | 10 / 1 / 0 | yes |
| Japan | `jp` | 2 | 3 | 3 | 1 | 1 | 7 | 3 | 4 | 2 | 1 | 13 | 11 / 1 / 1 | yes |
| South Korea | `kr` | 2 | 3 | 4 | 2 | 3 | 4 | 2 | 2 | 1 | 1 | 12 | 12 / 0 / 0 | yes |
| New Zealand | `nz` | 2 | 4 | 3 | 2 | 3 | 4 | 2 | - | 2 | 1 | 14 | 3 / 11 / 0 | yes |
| African Union | `au-union` | 3 | 1 | - | 1 | 2 | - | 1 | - | - | - | 5 | 3 / 2 / 0 | unclear |
| Argentina | `ar` | 3 | - | 2 | 1 | 1 | 4 | 2 | 3 | 2 | - | 8 | 2 / 2 / 4 | unclear |
| Brazil | `br` | 3 | 2 | 1 | 1 | 1 | 5 | 3 | 2 | 4 | 1 | 12 | 7 / 2 / 3 | yes |
| China | `cn` | 3 | 2 | 2 | 2 | 3 | 2 | 1 | 1 | 2 | - | 9 | 5 / 1 / 3 | yes |
| Indonesia | `id` | 3 | 2 | 1 | 1 | 1 | 3 | 2 | 2 | 1 | 1 | 8 | 0 / 2 / 6 | yes |
| Italy | `it` | 3 | 2 | 3 | 1 | 1 | 4 | 3 | 2 | 1 | 2 | 10 | 8 / 2 / 0 | yes |
| Mexico | `mx` | 3 | 1 | 3 | 1 | 1 | 3 | 1 | 3 | 2 | 2 | 8 | 0 / 1 / 7 | yes |
| Russia | `ru` | 3 | 2 | 1 | 1 | 1 | 2 | 1 | 1 | 1 | - | 7 | 0 / 0 / 7 | yes |
| Saudi Arabia | `sa` | 3 | 2 | 2 | 1 | 1 | 2 | 1 | - | 1 | 1 | 8 | 0 / 1 / 7 | unclear |
| South Africa | `za` | 3 | 2 | 2 | 3 | 1 | 3 | 1 | 2 | 1 | 1 | 8 | 2 / 1 / 5 | yes |
| Türkiye | `tr` | 3 | 1 | 2 | 1 | 1 | 3 | 1 | 3 | 1 | 1 | 8 | 6 / 1 / 1 | yes |
| United Arab Emirates | `ae` | 3 | 1 | 2 | - | 1 | 4 | 2 | 5 | 1 | 2 | 8 | 1 / 2 / 5 | unclear |
| **All (25)** | | | **49** | **57** | **43** | **38** | **86** | **61** | **60** | **40** | **29** | **262** | **148 / 50 / 64** | |

Gaps worth knowing about:

- **Accountability.** Only the UK (SM&CR), Australia (FAR), Hong Kong (MIC), Singapore (IAC guidelines) and Korea
  (responsibility map) have individual accountability regimes in the SM&CR sense. The US, China, Argentina and Russia
  show none. Elsewhere the counts reflect board and management duties.
- **AI.** The only binding AI statutes are the EU AI Act, Korea's AI Basic Act, Italy's Legge 132/2025 and Japan's
  promotion act. Elsewhere, AI and model risk is supervisory guidance, for example SR 26-2 (US; replaced SR 11-7 in
  April 2026), PRA SS1/23, OSFI E-23, MAS AI risk management and FSA Japan.
- **African Union.** It has no financial regulator. Its file holds AU-level instruments only (the Malabo
  Convention, the AI strategy, the Data Policy Framework and the AfCFTA) and points to South Africa (`za.yml`).

## Phased roadmap

The order is set by three tests, in this order:

1. **Text licence.** Can lexcore commit verbatim text (`store_text: true`)? Pinning is the core of lexcore, so a
   hash-only jurisdiction loses the self-contained, reviewable corpus, and every observation's quote check (the
   `registry.py` check that a quote appears in the provision text) falls back to the hash.
2. **Machine readability.** Is there a stable XML/JSON API or bulk download, or only HTML or PDF behind bot
   protection? This decides whether an `ingest` connector is cheap and drift checks are reliable.
3. **English availability.** Is there an authoritative English text, an unofficial translation, or none? This
   decides reviewer cost and whether observations can quote English. Authoritative English ranks above
   translation-only.

### Phase 1: existing corpora and rule packs, plus India and Singapore

| Jurisdiction | Why |
|---|---|
| United Kingdom | Corpus connector exists (`legislation-uk`). OGL v3, XML API, authoritative English. FSMA s.21 and the Financial Promotion Order feed the finprom pack. Note: the FCA Handbook is not on legislation.gov.uk; its reuse terms were read (fca.org.uk/legal and the Handbook T&Cs, 2026-12-21) but are unclear — clause 25 grants OGL v3.0 reuse, yet clause 35.3 (acquisition only via the API) and clause 24 (copyright reserved) leave verbatim public-repo redistribution unsettled — so it stays hash-only (see register/gb.yml text_licence.notes). |
| European Union | Corpus connector exists (`eurlex`). Decision 2011/833/EU reuse, English authentic. The MiCA rule pack. Practical note: EUR-Lex HTML returns an HTTP 202 bot challenge, but the Cellar endpoint (`publications.europa.eu/resource/celex/<CELEX>`) returned every OJ text we tried. |
| United States | Corpus connector exists (`ecfr`). Public domain. SEC offerings and Reg BI packs. FINRA rules are copyrighted, so hash-only. |
| India | A large market with authoritative English statutes. s.52(1)(q) of the Copyright Act permits reproducing Acts and gazette matter. Weak points: India Code has no API and is migrating domains, and RBI/SEBI directions are hash-only until their terms are checked. |
| Singapore | Book roadmap. Authoritative English, and SSO clause 13 grants reproduction permission. Conditions: copyright and permission notices, automated extraction only from 03:00 to 07:00 SGT, and the permission is revocable (removal required), so the connector must support purge and fallback to hash-only. MAS instruments are hash-only for now. |

### Phase 2: machine-readable portals with clear reuse licences (verified)

| Jurisdiction | Licence (verified) | Machine-readable source (verified) | English | Verdict |
|---|---|---|---|---|
| Hong Kong | DATA.GOV.HK terms: free reproduction and distribution, commercial included (opened) | HKLM XML bulk ZIPs on DATA.GOV.HK; six ordinances opened inside them | Authoritative (bilingual, equally authentic) | **Phase 2, first** |
| Canada | OGL-Canada on `justicecanada/laws-lois-xml` (opened) | Official XML on GitHub, updated 2026-12-11; all federal files below confirmed | Authoritative (EN/FR equally) | **Phase 2** |
| Australia | CC BY 4.0 for the Federal Register, APRA and ASIC (opened) | OData API for metadata (opened); text as HTML/DOCX/PDF (no XML text found) | Authoritative | **Phase 2** |
| Japan | Copyright Act Art. 13, plus e-Gov terms: PDL1.0, CC BY 4.0-compatible (read) | e-Gov API v2, JSON/XML, no key; all law IDs opened; connector `egov` | Unofficial (MOJ JLT, not authoritative) | **Phase 2** |
| South Korea | Copyright Act Art. 7, plus MOLEG free-use statement incl. commercial (opened) | Open API; it needs registration of the server IP and domain (tested) | Unofficial (KLRI, reference only) | **Phase 2** |
| New Zealand | Copyright Act 1994 s.27, plus the legislation.govt.nz copyright page: free reproduction in any format without permission (seen, not opened) | PCO source XML with a published schema, and a JSON API (`api.legislation.govt.nz/v0`) that needs a key requested by email (401 without one, tested). The website answers scripts with an AWS WAF challenge (tested) | Authoritative (enacted in English) | **Phase 2 (added)**, with Australia |
| Germany | UrhG s.5 (statutory); portal permits download | Per-law XML and a daily `gii-toc.xml` (opened) | Partial unofficial (BDSG yes; KWG/WpHG only via BaFin) | **Phase 2 (added)** |
| France | Licence Ouverte for LEGI (data.gouv.fr API: licence `fr-lo`) | LEGI XML dumps; PISTE API (OAuth); legifrance.gouv.fr returns 403 to scripts | Minimal, not authoritative | **Phase 2 (added), last** |
| Brazil | Lei 9.610/1998 art. 8 IV (opened) | **Not verified.** Planalto is HTML only, the LexML SRU sits behind a security check, and normas.leg.br has no documented API | No official English | **Moved to Phase 3**, first in the queue |

New Zealand passes the first and third tests outright: s.27 removes copyright from Acts and regulations and the law
is in English. The second test passes only with a PCO API key, because the website blocks scripted fetches, so its
place is conditional on getting one (as Korea's is on server registration). Until then nothing can be pinned, and
the copyright page must still be opened and quoted. RBNZ and FMA documents stay hash-only.

Germany and France were not on the candidate list, but they meet both Phase 2 tests. They also carry the national
layer on top of the EU corpus that already exists, so they come at little extra cost. Within Phase 2 the order
follows English availability: authoritative-English jurisdictions (HK, CA, AU, NZ) first, translation-only ones
(JP, KR, DE) next, and FR last.

### Phase 3: the rest

| Sub-tier | Jurisdictions | Blocking issue |
|---|---|---|
| 3a: licence clear, no API | Brazil, Italy, Türkiye | Italy: the Normattiva note permits reproduction with attribution and the URN resolver works, but the dati.normattiva.it API is unconfirmed. Türkiye: Law 5846 Art. 31 (opened) frees even regulator communiqués; the PDFs are stable but there is no API. Brazil: see above. |
| 3b: statutory licence, HTML/PDF only, access friction | China, South Africa, Mexico, Indonesia | No API. Bot protection or no response from scripts (diputados.gob.mx, peraturan.bpk.go.id); PDFs of gazettes. No authoritative English except South Africa. |
| 3c: licence unclear (hash-only) | Argentina, Saudi Arabia, UAE, African Union | No reuse terms or statutory exclusion confirmed. UAE free zones (DFSA, ADGM) are English common-law rulebooks and may be the quickest win if their terms allow. |
| Record only | Russia | See the Russia note. |

## Text-licence findings

These findings decide `store_text` for every document. The rule in [AGENTS.md](../AGENTS.md) applies: a
`store_text: false` document must never have its text committed, quoted in an issue or printed in logs.

**1. Storage and redistribution allowed under an express licence or permission, with attribution:**

| Jurisdiction | Basis | Status |
|---|---|---|
| United Kingdom | Open Government Licence v3.0 (legislation.gov.uk footer) | opened |
| European Union | Commission Decision 2011/833/EU | confirmed via legislation.gov.uk's reuse statement; EUR-Lex notice not rendered |
| Australia | CC BY 4.0 (Federal Register terms; APRA; ASIC). Prescribed attribution wording | opened |
| Canada | OGL-Canada (laws-lois-xml LICENSE.md). Reproduction of Federal Law Order in addition | opened |
| France | Licence Ouverte / Etalab (LEGI dataset) | opened (API metadata) |
| Hong Kong | DATA.GOV.HK terms (includes an indemnity) | opened |
| Italy | Normattiva note legali: cite the source and state that the text is non-authentic and free | opened |
| South Korea | MOLEG copyright page: free use including commercial; plus Copyright Act Art. 7 | opened |
| Singapore | SSO Terms clause 13: conditional, **revocable**, extraction 03:00 to 07:00 SGT only | opened |
| United States | 17 U.S.C. 105 (public domain) | statutory |
| Japan | Copyright Act Art. 13 plus e-Gov terms: PDL1.0 (source statement; CC BY 4.0-compatible) | statutory; terms read in a browser (2026-12-17) |
| New Zealand | Copyright Act 1994 s.27 (no copyright in Acts, regulations, Bills) plus the legislation.govt.nz copyright page and API terms: reproduce in any format or media, free, without permission | statutory; terms seen in search results only (site blocks scripts) |

**2. Storage allowed by a statutory exclusion of official texts from copyright (no portal licence needed, but quote the
provision in the corpus `licence` field):** Germany (UrhG s.5), Brazil (Lei 9.610 art. 8 IV, opened), Türkiye (Law
5846 Art. 31, opened), China (Copyright Law Art. 5), South Africa (Copyright Act s.12(8)(a)), Mexico (LFDA Art. 14
fr. VIII), Indonesia (Law 28/2014 Art. 42), India (Copyright Act s.52(1)(q)) and Russia (Civil Code Art. 1259(6)). We
opened the article text only for Brazil and Türkiye; for the others the provision should be opened and cited before
`store_text: true` is set.

**3. Unclear, so hash-only (`store_text: false`) until resolved:** Argentina (no exclusion or portal terms found),
Saudi Arabia, the UAE and the African Union (au.int is marked "© The African Union Commission"; its terms and
copyright URLs return 404).

**4. The regulator layer is often unclear even where statutes are free.** Several sources fall outside the statute
licence and should default to hash-only until checked: the FCA Handbook, FINRA rules, OSFI guidelines and CSA/OSC
instruments, BaFin circulars (MaRisk, BAIT), the AMF General Regulation and ACPR doctrine, Banca d'Italia circulars and
CONSOB regulations, RBI and SEBI directions, MAS notices and guidelines, HKMA and SFC guidance, SAMA rules, CBUAE
regulations, Bank of England/PRA statements, and RBNZ and FMA documents. The exceptions are APRA and ASIC (CC BY 4.0), US agencies (public
domain), Korean FSC administrative rules on law.go.kr (Art. 7), Turkish communiqués and circulars (Art. 31) and
Brazilian CMN/BCB/CVM acts (art. 8 IV, as atos oficiais).

## Translation policy notes

lexcore pins the authoritative language. An English translation is pinned only as a separate,
`authoritative: false` document, and observations must quote the authoritative text.

| Jurisdiction | Official English | Authoritative | Policy |
|---|---|---|---|
| United Kingdom, United States, Australia, New Zealand | Yes (the law is in English) | Yes | Pin English. |
| European Union | Yes (one of 24 authentic languages) | Yes | Pin EN; check other language versions when a reading turns on wording. |
| Canada | Yes | Yes, equally with French | Pin EN and FR together; an observation should note bilingual reading where relevant. |
| Hong Kong | Yes | Yes, equally with Chinese (Cap. 5) | Pin EN and zh-Hant from the same XML release. |
| Singapore | Yes | English is the language of the law, but the SSO consolidation is not the authoritative text (cl. 8) | Pin SSO English; record the Gazette as the authority. |
| India | Yes | Yes for central Acts (English text authoritative) | Pin English; Hindi versions optional. |
| South Africa | Yes for most financial Acts | The signed language is authoritative | Check the signed language per Act. |
| Japan | Partial (MOJ Japanese Law Translation) | No | Pin Japanese; attach the JLT text as non-authoritative where available (many are tentative). |
| South Korea | Partial (KLRI / law.go.kr English) | No; Korean prevails (MOLEG) | Pin Korean; translations lag amendments. |
| China | Partial (NPC English for major laws) | No | Pin Chinese. |
| Germany | Partial (portal translations for BDSG and others; BaFin for KWG/WpHG/MaRisk) | No | Pin German. |
| France | Minimal (Légifrance translations; AMF RG in English) | No | Pin French. |
| Italy | Courtesy translations by CONSOB and Banca d'Italia | No | Pin Italian. |
| Brazil | Courtesy English for some BCB/CMN norms | No | Pin Portuguese. |
| UAE | Yes for federal laws (Arabic authoritative); DIFC and ADGM law is English and authoritative | Federal: no. DIFC/ADGM: yes | Pin Arabic for federal law; pin English for the free zones. |
| Saudi Arabia | Yes for many instruments (BOE, SAMA, CMA, SDAIA) | No | Pin Arabic. |
| Mexico, Argentina, Indonesia, Türkiye, Russia | None official | n/a | Pin the national language. |
| African Union | Yes (an AU working language) | Per each treaty's authentic-texts clause | Pin EN after checking the clause. |

## Russia note

Russia is a G20 member, so `ru.yml` lists the main instruments for completeness: the securities market law, the
AML law, the personal data law, the digital financial assets law, the advertising law, Bank of Russia Regulation
716-P and the national AI strategy decree. The record is neutral and factual. The jurisdiction is **priority 3 and
`record_only: true`**. No fetch tooling, ingest connector or formalisation work is planned, and every instrument
stays `unverified`. Revisit only if the maintainers decide to.

## Good first issues

1. **Open and confirm the Korea administrative-rule article numbers.** The entries are `opened`, but article references
   in the notes (e.g. FSCMA Art. 57, FCPA Art. 22) come from memory. Check them against law.go.kr.
2. **Register a server for the Korea Open API** (open.law.go.kr) and record the IP/domain registration steps in the
   `kr.yml` notes.
3. **Read the EUR-Lex legal notice** and quote the reuse clause in `eu.yml`, replacing the indirect confirmation.
4. **Find the FCA Handbook reuse terms** and decide `store_text` for COBS, PRIN, SYSC and COCON.
5. **Open and pin the France entries marked unverified and seen** (CMF, Loi 78-17, Code de la consommation, RGAMF)
   from the LEGI dump; add LEGIARTI IDs.
6. **Pin the new FRL ID for the revised APRA CPS 230** (in force from 1 July 2026) and for CPS 234.
7. **Add the official English URL for the Japan entries** (Japanese Law Translation pages for FIEA, PSA, APPI and the
   Criminal Proceeds Act), marked `authoritative: false`.
8. **Confirm the dati.normattiva.it API and licence.** If both are clear, propose moving Italy to Phase 2.
9. **Find a full-text API for Brazil** (LexML, normas.leg.br, the Senado or Câmara open data). If one exists, propose
    moving Brazil back to Phase 2.
10. **Find the reuse licence (or statutory exclusion) for Argentina's law portal** (argentina.gob.ar/normativa,
    InfoLEG, SAIJ, datos.gob.ar).
11. **Find the reuse terms for the DFSA and ADGM rulebooks.** They are English common-law rulebooks modelled on the
    FCA Handbook, so they would make a quick win for UAE coverage.
12. **Open the statutory-exclusion provisions** for China (Copyright Law Art. 5), South Africa (s.12(8)(a)),
    Mexico (LFDA Art. 14), Indonesia (Art. 42) and India (s.52(1)(q)), and quote them in the `text_licence.notes`.
13. **Replace placeholder URLs.** Every instrument whose URL is a regulator home or listing page ("to pin" in the
    notes) needs its direct document URL.
14. **Confirm the MAS AI Risk Management Guidelines final text and effective date** and update `sg-mas-ai-rm`.
15. **Confirm the RBI Master Direction status.** RBI consolidated many Master Directions in late 2025, so check whether
    `in-rbi-kyc-md` and `in-rbi-it-outsourcing` are superseded.
16. **Add a schema check for `register/*.yml`.** A small pytest that every file has the required keys, valid enums and
    a unique `id`.
17. **Pin the EBA third-party risk guidelines** once the EBA publishes the reference number and application date.

## Roadmap issues (one per jurisdiction)

- **[gb] Extend UK corpus beyond FSMA s.21.** Add the FPO 2005 exemptions, MLR 2017 CDD and DUAA 2025 ADM via the
  existing `legislation-uk` connector. Resolve the FCA Handbook licence before ingesting COBS 4/4.12A. Then map the
  finprom rule pack onto pinned provisions.
- **[eu] Switch the EUR-Lex connector to Cellar and add DORA, AI Act Annex III, AMLR and TFR.** EUR-Lex HTML is
  bot-challenged; Cellar content negotiation works. Pin the MiCA marketing-communication articles first for the rule
  pack. Track the digital-omnibus changes to the AI Act and GDPR.
- **[us] Add Reg D, Rule 144 and Reg S to the eCFR corpus, and pin SR 26-2.** The offerings pack needs 230.501-508
  and 230.144. SR 26-2 replaced SR 11-7 for model risk, so pin both. FINRA 2210 stays hash-only.
- **[in] Build an India Code connector (statutes) with hash-only RBI/SEBI.** Handle the indiacode.nic.in to
  indiacode.gov.in migration. Pin the PMLA, the DPDP Act and Rules, and Companies Act s.42. Hash-pin the KYC MD, the
  IT outsourcing MD and the CSCRF.
- **[sg] Build an SSO connector that respects clause 13.** Schedule fetches from 03:00 to 07:00 SGT, add the
  required notices, and support purge on revocation. Pin SFA Part 13, the PSA and the PDPA. MAS instruments stay
  hash-only.
- **[hk] Ingest Hong Kong legislation from the DATA.GOV.HK XML.** Use the HKLM ZIPs (EN and zh-Hant) and
  per-chapter range reads. Pin Cap. 571, 32, 615, 656, 486 and 155. HKMA and SFC guidance stays hash-only.
- **[ca] Ingest federal law from justicecanada/laws-lois-xml.** Pin the Bank Act Part XII.2, the PCMLTFA and its
  Regulations, and PIPEDA in EN and FR. OSFI guidelines (E-23, B-10, B-13, E-21) are hash-only pending terms.
- **[au] Build a Federal Register of Legislation connector (CC BY 4.0).** Use the OData API for versions and the
  DOCX/HTML text. Pin the Corporations Act s.708, the DAFA 2026, the FAR, the AML/CTF Rules 2025 and APRA CPS 230/234
  (also CC BY).
- **[jp] Build an e-Gov API v2 connector.** Pin the FIEA, the FIB Cabinet Office Order, the PSA and the Criminal
  Proceeds Act. Plan a re-pin when the 2026 FIEA crypto transfer commences. Attach JLT translations as
  non-authoritative.
- **[kr] Build a law.go.kr Open API connector.** Register the server, then pin the FCPA, FSCMA, PIPA Art. 37-2,
  Credit Information Act Art. 36-2 and the AI Basic Act. Include the FSC administrative rules (outsourcing,
  e-finance).
- **[nz] Build a New Zealand Legislation API connector**
  ([#131](https://github.com/esploro-group/lexcore/issues/131)). Request a PCO API key, then read version records from
  `api.legislation.govt.nz/v0` and fetch the PCO XML. Pin FMC Act Schedule 1 cl. 3 and subpart 6A (CoFI), the FMC
  Regulations 2014, AML/CFT Act ss.58-59 and Privacy Act s.22 (IPPs incl. 3A). RBNZ BS11 and FMA material stay
  hash-only.
- **[de] Add a gesetze-im-internet XML connector for the German national layer.** Pin KWG s.25a-25c, WpHG s.63,
  VermAnlG, KMAG and GwG. Record the BAIT repeal (end-2026). Keep MaRisk hash-only until BaFin's terms are known.
- **[fr] Ingest the French national layer from the LEGI dump.** Pin CMF L.533-12, the arrêté of 3 November 2014 and
  the credit-advertising rules of the Code de la consommation. Register for PISTE for incremental updates. The RGAMF
  stays hash-only.
- **[it] Pin the Italian national layer via Normattiva URNs.** Pin the TUF, the TUB, D.Lgs. 129/2024, D.Lgs. 231/2007
  and Legge 132/2025 with the required attribution. Confirm the dati.normattiva.it API. Banca d'Italia Circ. 285
  stays hash-only.
- **[br] Scope a Planalto HTML connector.** The licence is clear (art. 8 IV), but there is no API, so scope HTML
  segmentation of Planalto compiled texts and CVM pages. Pin the LGPD art. 20, CVM 160 and Res. BCB 520. Revisit if a
  LexML or normas.leg.br API appears.
- **[tr] Pin Turkish law from mevzuat.gov.tr PDFs.** Law 5846 Art. 31 permits storage, including SPK communiqués. Pin
  CML 6362 (Law 7518 crypto articles), KVKK Art. 11 and the SPK CASP communiqués. This needs PDF segmentation.
- **[cn] Record-level pinning of the Chinese financial and data statutes.** Pin the Securities Law, the PIPL Art. 24,
  the AML Law (2024), PBOC Notice 237 and the CAC GenAI Measures from npc.gov.cn and the regulator HTML. Expect access
  variability from outside mainland China.
- **[za] Pin South African Twin Peaks instruments.** Pin the FSRA, Joint Standards 1/2023 and 2/2024 (incident
  notification) and POPIA s.71. Open s.12(8)(a) first. Gazette PDFs only.
- **[mx] Find a reachable source for Mexican federal law.** diputados.gob.mx and dof.gob.mx did not answer scripts.
  Then pin the Ley Fintech, the LFPDPPP (2025) and the LFPIORPI thresholds.
- **[id] Get scripted access to Indonesian sources.** JDIH BPK and JDIH OJK sit behind Cloudflare. Pin UU P2SK,
  POJK 27/2024 (as amended) and the PDP Law. Confirm the POJK numbers marked "from memory".
- **[ar] Resolve the Argentina licence, then pin capital markets and PSAV rules.** Until then, hash-only for Ley
  26.831 and RG CNV 1058/2025. The PSAV thresholds are good formalisation targets.
- **[sa] Resolve the Saudi licence and BOE access.** laws.boe.gov.sa and cma.gov.sa did not answer scripts. Confirm
  the decree references (AML M/20) and the SAMA Rulebook sections. Hash-only meanwhile.
- **[ae] Split the UAE into federal and free-zone tracks.** Federal: FDL 6/2025, the 2025 capital-market and AML
  decree-laws (numbers to confirm), hash-only. Free zones: check the DFSA and ADGM rulebook terms, which could reuse
  the UK packs.
- **[au-union] Record AU instruments; no financial work.** Pin the Malabo Convention hash and its ratification status
  list. Cross-link to `za.yml`. Resolve the AUC copyright position before storing any text.
- **[ru] Russia: record only.** Keep `ru.yml` as a neutral, factual list. No fetch tooling, no ingestion and no
  formalisation are planned. Close unless the maintainers reopen it.
