# Solution space map

This page is for researchers and for anyone who comes later and wants to try to make fake nude images of women and children harder to make. It lists every path we know of, in one frame, with what was tried, what the sources report, and what has never been tested. It also says how to add a path nobody has thought of yet.

Last reviewed: 8 December 2026

Nothing here is a solution. No path on this page is shown to work against a determined attacker, and none of our own tests protects anyone. Every source claim is in the [claims ledger](claims-ledger.md) with a label: Measured, Reported or Guess. "Not found" means our searches did not find a study. That is not proof that none exists.

## What "complete" means here

We cannot prove that no path is missing. Nobody can. What we can do is make the gaps visible. Every path on this page sits in a cell of two grids: the stage of the abuse chain it acts on (section 1) and the scarce resource of the abuser it takes away (section 3). A new idea has to name its cell. An empty cell is a place to look. If you can name a cell that has no row, the map is missing a stage or a resource, and you should add it.

## 1. The abuse chain

| Stage | What happens | Who can act |
|---|---|---|
| S1 Capture | A photo is taken | Photographer, device maker |
| S2 Publish | The photo is posted or sent | Owner, family, school, platform |
| S3 Obtain | The abuser gets a copy | Owner, platform, scraper defences |
| S4 Tool | The abuser finds a tool: an app, a site, an open model, an API | App stores, search, regulators, courts |
| S5 Supply | The tool exists: models, training data, hosting, payments, ads | Model makers, hubs, cloud, payment firms, ad networks |
| S6 Make | The tool edits the photo | Tool maker, model weights, the photo itself |
| S7 Spread | The fake is shared | Platforms, chat apps, hosts |
| S8 Harm and response | The person is hurt. Takedown, law and support follow | Victim, helplines, police, courts, schools |

Seven kinds of lever act on a stage. **Prevent** makes the act impossible. **Degrade** makes the result worse or the effort larger. **Deter** raises the legal or social cost. **Detect** finds the fake. **Trace** links it to a maker. **Remove** takes it down. **Remedy** helps the victim.

## 2. The map

Status words, in order of strength. **Tested here, failed:** we ran it and it did not pass our fixed limits, for the scope stated. **Reported works, not shown to hold:** a source claims an effect, from the authors' own tests, and it has not been tested against an attacker who adapts. **Reported fails:** a source shows it fails or is bypassed. **Reported partial:** works in some cases. **Reported, no effect measured:** the thing exists and nobody measured whether it changes abuse. **Not tested:** we have a design and have not run it. **Not found:** no study found. **Not searched:** we have not looked.

### S1 and S2: capture and publish

| ID | Path | Lever | Status | Evidence | A pass would be | Blocked by |
|---|---|---|---|---|---|---|
| P-01 | Signed capture on the device (Content Credentials on camera output) | Trace | Reported partial. One phone maker says its camera signs JPEGs | C-107 | Signed originals surviving upload on named platforms, and a signed original helping a victim prove which image is real | Signing a real photo does not stop an edit of a copy. Platforms strip metadata. No survival rates found |
| P-02 | On-device nudity filters in messaging and camera apps | Prevent, Detect | Not searched in depth. One vendor feature was seen by name only | none | A filter that blocks sending or receiving nude fakes of a person, measured on real use | Local open tools sit outside it |
| P-03 | Posting habits: private accounts, fewer full body or high resolution photos, consent before posting | Prevent | Not found for any effect. Guess that it helps | C-111 | A study where a change in posting predicts fewer fakes | The abuser is often a peer who already has the photo (C-110). A model can learn a face from about 20 images (C-111) |

### S3: obtaining the photo, and changing the photo itself

| ID | Path | Lever | Status | Evidence | A pass would be | Blocked by |
|---|---|---|---|---|---|---|
| P-04 | Invisible pixel changes (plain and JPEG-aware PGD against a face matcher) | Degrade, Prevent | **Tested here, failed.** One face model, 20 synthetic faces, attackers up to level 2. Cheap denoising recovered 18 of 20 faces | C-051, C-052, C-055, C-056, C-059 | The Gate 1 numbers in the [test plan](../docs/research/test-plan.md) on held-out attackers | The attacker moves last. A face match is a proxy for an edit |
| P-05 | Pixel changes tuned through many transformations and a denoiser (arm `dist`) | Degrade | Not tested. Prediction on record: under 50 points on held-out attackers | C-064, C-074, C-080, C-082, C-084 | The same Gate 1 numbers | Needs the arm code. Fixed denoisers are weaker than learned ones (C-089) |
| P-06 | Pixel changes aimed at the editor, with its autoencoder in the loop (FaceLock, PhotoGuard, AEGIS, Anti-Inpainting, IDProtector, FaceShield and similar) | Degrade | Reported works, not shown to hold. FaceLock: face similarity of the edit 0.315 against 0.833 undefended, and 0.504 after DiffPure | C-058, C-077, C-078, C-086, C-093 | A real editor, an unseen second editor, held-out attackers, after JPEG and resize | Needs a GPU and a service whose terms allow face edits. One editor in the main test. Newer editors may need new tuning |
| P-07 | A learned attacker in the loop, or a protector trained against a trained purifier | Degrade | Reported fails. A learned adapter on the autoencoder broke nine protections without a purifier | C-059, C-089 | A protection that holds against a learned attacker it did not train against | The attacker moves last |
| P-08 | Warps and geometric changes (flow fields, landmark moves) | Degrade | **Tested here, judged negative for the arm as built.** The five-point alignment undoes a shift, turn or zoom but not a smooth bend (70 to 134 percent of a random bend's displacement is left). Random bends up to 8 pixels leave the face match at 99 percent, so only a tuned warp could work. The tuned arm `bend` and two geometric attackers were built and fixed in Amendment 2. With no processing and no attacker, no budget in the list lowers the face match on more than 1 of 20 photos (C-126). The owner's run at a budget of 1, which is not the rule's budget, gives drops of 6.7 and 0.0 points (C-127). A 3 photo diagnostic shows the tuning barely lowers the similarity and that its assumed landmarks differ from the detector's (C-128). The judged run at the rule's budget of 0.5 gives drops of 5.3 and 0.0 points against a pass number of 50, so the arm does not pass (C-129). Prediction on record, under 50 points, held on the second group | C-090, C-117, C-118, C-119, C-126, C-127, C-128, C-129 | Done at 0.5, not passed. Any change to how the tuning finds landmarks needs a declared amendment before a new judged run. Only if an arm reached 50 points: a second face model and a human look at visibility | Warps cost PSNR and SSIM fast: a 2 pixel tuned bend already broke the SSIM floor on two photos. Visibility of a face warp is unknown. `align5` removes landmark-relative movement |
| P-09 | Changes in other bands, colour only, three band stacks | Degrade | Not tested. Arms of Experiments A and B | C-064, C-080 | The preregistered numbers in the test plan | Needs the arm code |
| P-10 | Adversarial patches, makeup and worn patterns | Degrade | Reported against face recognition in the physical world. Not against editing | C-069 | An edit that fails on a photo of a person wearing it | Visible. Many photos have no such thing |
| P-11 | Visible overlays and lower resolution | Degrade | Guess: does not block an editor that repaints the region. Overlay removal tools exist | C-092, C-095 | A measurable drop in edit quality at a resolution people still accept | No study found |
| P-12 | Making the tool's moderation refuse the photo (MIRAGE) | Prevent | Reported works, not shown to hold, against closed editing APIs. 88 percent claimed, abstract only | C-087, C-088, C-094 | Refusal that survives JPEG and unseen moderation | Open editors have little or no image moderation. Covers closed APIs only |
| P-13 | Keeping photos from scrapers: crawler blocks, "do not train" signals | Prevent | Reported partial, for training crawlers only. Large companies' crawlers mostly respect robots.txt and AI assistant crawlers mostly do not. Compliance falls as directives get stricter. Cloudflare's block was on for 5.7 percent of its sites. Nothing found on a person scraping one individual's photos | C-123 | Fewer photos of a person found in scrape sets, after a block | Peers and screenshots bypass it. Most owners cannot edit robots.txt on their platform. A photo someone else posted is out of the owner's hands |

### S4: finding a tool

| ID | Path | Lever | Status | Evidence | A pass would be | Blocked by |
|---|---|---|---|---|---|---|
| P-14 | Laws against making or supplying the tool. UK: offence in force 29 June 2026, up to 3 years. EU: ban applies from 2 December 2026 | Deter | Reported, no effect measured. No prosecution or market exit found | C-096, C-097, C-124, C-125 | Fewer tools reachable from the country, over time, measured | Makers sit offshore. The EU text allows systems with reasonable technical safeguards |
| P-15 | Regulator orders and fines against sites | Deter, Prevent | Reported partial. Seven services in Australia withdrew or agreed to comply. A UK fine was £50,000 plus £5,000 and the firm blocked UK addresses | C-099 | A service gone, and not back under a new name | Geoblocking removes access in one country. No reappearance data |
| P-16 | Lawsuits against operators | Deter, Prevent | Reported partial. San Francisco: 10 of the most visited sites offline or inaccessible in California by June 2025 | C-100 | The same sites staying gone, worldwide | Scope is one state. Displacement unmeasured |
| P-17 | App store removal and search and ad controls | Prevent | Reported fails to hold. About 40 percent of nudify search hits could nudify women. 15 Apple and 7 Google apps removed only after outside exposure | C-101, C-066 | Fewer such apps live over months, measured | Web services need no store. Reappearance speed not measured |
| P-18 | Cutting payments, hosting, CDN and sign-in | Prevent | Reported, no effect measured. 85 sites mapped. Amazon or Cloudflare served 62. Google sign-in on 53 | C-101, C-102 | Revenue and traffic falling after a cut | Operators switch provider or use crypto. No before and after study |
| P-19 | Search delisting, registrar and ISP blocking | Prevent | Not found. A regulator has the power for delisting | C-099 | Traffic falling after action | Mirrors and new domains |

### S5: the supply chain

| ID | Path | Lever | Status | Evidence | A pass would be | Blocked by |
|---|---|---|---|---|---|---|
| P-20 | Curating training data (removal of abuse material) | Prevent | Reported partial. LAION removed 2,236 suspected links. Filters on children keep false positives at 13 to 35 percent. Fine-tuning on 1,000 child images restores the concept | C-105 | A base model that cannot be fine-tuned back | Already released weights stay out there |
| P-21 | Concept erasure in the weights | Prevent | Reported fails. Erased objects came back in under 7 minutes on one card. Nudity was not tested | C-070, C-104 | Erasure that survives fine-tuning on a nudity test | Single paper. Newer methods not read |
| P-22 | Immunising weights against fine-tuning (GIFT, IMMA) | Prevent | Reported works, not shown to hold. One model, one concept, no adaptive attack | C-104 | Survives a targeted attack and does not damage safe concepts | The authors admit no guarantee |
| P-23 | Tamper-resistant weights for image models | Prevent | Not found. The only match was for language models | C-104 | A benchmark of image editors | Not found |
| P-24 | The safety checker and an age gate on the input photo | Prevent | Reported fails. The checker is a separate part and can be dropped. Age estimators flip 28 to 83 percent of predicted minors to adult after simulated edits | C-105 | A gate that holds against an attacker who controls the pipeline | Local pipelines drop the gate |
| P-25 | Refusal in commercial editors | Prevent | Reported partial. Unsafe intent refused 87.1 percent (Gemini), 81.6 percent (GPT), 7.2 percent (Qwen API), 0 percent (open weights). A neutral instruction on an unsafe image was refused only 22 to 24 percent | C-088 | Refusal driven by the image and not only the text, on real person photos | Not tested on real person photos. Open weights have no refusal |
| P-26 | Model hub and licence controls | Prevent | Reported fails to hold. After a hub banned real person models, over 5,000 were re-uploaded elsewhere. 63 percent of NSFW models had been deleted at least once, and 98.7 percent were on an archive | C-103 | Fewer likeness models available, measured | Copies on archives and disks |
| P-27 | A consent registry or face blocklist that editors check | Prevent | Reported, no effect. A registry exists. No editor is named as checking it | C-108 | An editor that refuses an enrolled face, with a published test | Cannot bind local open weights |
| P-28 | Watermarking the output of AI tools | Trace | Reported partial. Works on closed tools only. Regeneration cut decoding to 7 to 25 percent for three research schemes. VINE keeps 20 to 25 percent unguided and about 0 to 1.6 percent under a guided attack | C-060, C-061, C-091, C-107, C-120 | A mark that survives edits and shows which tool made it | Open pipelines add none |
| P-37 | Fingerprints that tie an output image to the model that made it | Trace | Reported partial. Benchmarks and methods exist. Removal attacks defeat them, and no method was both accurate and robust in every threat model. Names a model, not a person | C-120 | Attribution that survives JPEG, resize and a removal attack, on new generators and on open models people fine-tune | A privately run open model leaves no account to trace. A model name does not identify the abuser |

### S6 and S7: making and spreading

| ID | Path | Lever | Status | Evidence | A pass would be | Blocked by |
|---|---|---|---|---|---|---|
| P-29 | Detecting AI images with a classifier | Detect | Reported fails to generalise. Mean accuracy of open detectors fell from about 79 percent (2020 to 2021 generators) to about 38 percent (2024 generators). Compression and adversarial robustness were not tested | C-106, C-122 | A detector that holds on a generator it never saw, after JPEG and resize, with a stated false positive rate | A new generator breaks it. No nude fake detector accuracy found |
| P-30 | Platform scanning and hash matching | Remove | Reported partial. StopNCII holds about 2 million hashes. US law requires removal in 48 hours since 19 May 2026 | C-067, C-071, C-112 | Time to removal and re-upload rate for synthetic images, measured | Needs a reported image. An edited or regenerated copy may not match (C-071). No removal rate published |
| P-31 | Provenance check on upload: flag images with no signature | Detect | Not found as a tested system | C-107 | A flag rate that real photos mostly pass | Most files have no signature today |
| P-32 | Detecting that a mark was removed | Detect | Not found. A removal paper calls it open | C-061 | A test that flags a regenerated image | Open problem |
| P-38 | Forwarding limits and "forwarded many times" labels in chat apps | Slow spread | Reported partial, for misinformation in public groups. A limit of five slowed spread about tenfold in a simulation, with 20 percent of messages still reaching the whole network. The company reports 25 percent fewer forwards. Nothing found for images in small private groups | C-121 | Fewer people reached by a fake in a school group, measured with the app's own data | A school group is small, so a limit of five chats may not bind. Encrypted chats cannot be scanned. Our reading is a Guess |
| P-39 | Detecting the capability to make nude fakes of real people (face match plus sexual output), and detecting undress edits | Detect, Prevent | Reported early. A technical note says it takes both checks and names open tools. One undress detector reports F1 of 1.0 on 42 images | C-122 | A detector with a stated false positive rate that holds on new tools and after recompression | Tiny validation sets. Needs a face from the input, so it works on services that can be tested and not on local pipelines |

### S8: harm and response

| ID | Path | Lever | Status | Evidence | A pass would be | Blocked by |
|---|---|---|---|---|---|---|
| P-33 | Criminal law against users | Deter | Reported, no effect measured. South Korea: indictments 62 in 2024, 273 in 2025, 142 in January to August 2026. Cause unknown | C-098 | Falling offending after enforcement, not only rising cases | Cannot tell more offending from more detection |
| P-40 | Laws in other countries: India's synthetic media rules, Denmark's likeness right, France, Italy | Deter, Remove | Reported, no effect measured. India: labelling, metadata and takedown windows from 20 February 2026. Denmark: passed 3 December 2026, applies from 1 January 2027, protects every person | C-124, C-125 | Takedown times met on real reports, and offending falling, measured | Enforcement unknown. Windows not read in the Gazette. Makers are offshore |
| P-34 | Helplines and takedown services | Remove, Remedy | Reported, self-reported. One helpline reports over 94 percent removal across all intimate image abuse | C-112 | Time to removal and re-upload for synthetic images | No denominator. Not broken out for fakes |
| P-35 | School education | Prevent, Deter | Not found as a behavioural trial. One short intervention reports weaker intent in a survey | C-113 | A controlled trial with incident outcomes and follow up | No trial found |
| P-36 | Victim support | Remedy | Not found. No study compares support options by outcome | C-109 | The same | Small victim samples |

## 3. Second grid: the abuser's scarce resources

A path works if it takes away something the abuser needs and cannot get easily. This grid is how to find paths the first grid misses.

| Resource | Paths on the map | Gap, and a hypothesis |
|---|---|---|
| A photo | P-03, P-04 to P-11, P-13 | Peers often hold the original (C-110). Changing the photo helps only when the copy the abuser has is the changed one |
| A tool | P-14 to P-19 | Reappearance and displacement are unmeasured everywhere |
| Compute and weights | P-20 to P-23, P-26 | Only closed hosts can be controlled. Open weights cannot be recalled |
| Skill and ease | P-24, P-25 | The few young people who said they made such images named social media and app stores as how they found the tools (C-110, a very small sample). Friction at those routes was not studied |
| Money | P-18 | No before and after study |
| Anonymity | P-28, P-37 | Fingerprints can name a model and removal attacks defeat them (C-120). Nothing ties an output to a person who runs an open model privately |
| An audience | P-30, P-31, P-38 | Forwarding limits slow public rumours (C-121). Not shown for images in small private groups. Delay before a new account's images spread is not searched |
| Time and impunity | P-33, P-34 | Time to takedown for synthetic images is unmeasured |

## 4. What the evidence says about the whole map

These are findings from reading across the paths. Each rests on the ledger rows named, and the first one is our own inference.

1. **The most common abuser may already hold the photo.** Of teens who made or knew of such content, nearly two thirds said it involved a friend, ex or classmate (C-110). A change made to a photo before posting cannot help if the abuser has the unchanged original. This is a Guess drawn from C-110 and the plain warning in our README. It is the strongest argument against the pixel track as a whole. It does not make P-04 to P-11 worthless for photos published to strangers.
2. **Anything that edits the photo is a race the attacker joins last.** Fixed cleanup, learned removal and regeneration all beat the methods tested so far (C-055, C-056, C-059, C-060, C-089).
3. **Open weights cannot be recalled.** Erasure, immunisation, checkers, hub bans and data filtering each reduce effort and none removes the capability (C-103, C-104, C-105).
4. **Chokepoints on closed services show effects. Nobody measured them over time.** Sites went offline in a state or country (C-099, C-100). No study follows them afterwards.
5. **Success rates are self-reported and mix real and synthetic images.** None of the removal figures has a denominator or a time to removal for fakes (C-112).
6. **Detection decays as generators change.** A detector trained on old generators fails on new ones (C-106).
7. **The sources disagree on how common abuse is.** One survey gives 2 percent of young people who made such images, another 8 percent of teens, with different wording and samples (C-109). Treat the rate as unknown.
8. **A face match is not an edit.** Our own tests measure the match. Only a test on an editing model measures the edit, and none has been run.

## 5. Ranked open paths

Ranked by whether the test is possible without new permission and whether it sits outside the attacker-moves-last race. The numbers for P-05, P-08 and P-09 are fixed in the [test plan](../docs/research/test-plan.md). No other path has fixed numbers.

| Rank | Path | Cheapest next test | Needs |
|---|---|---|---|
| 1 | P-08 warps | Judged run done at 0.5 and not passed (C-129). The alignment does not undo a bend (C-118), and the arm as built shows no effect even with no attacker (C-126). A repair of the tuning is the owner's decision (decision 46) | CPU, the `ml` extra |
| 2 | Learned attacker added to our red team (the attack side of P-07) | A small denoiser trained on a tuning split, tested on a held-out split | CPU |
| 3 | P-05, P-09 | The preregistered arms | CPU, the `ml` extra |
| 4 | Time to removal for synthetic images (P-34, P-30) | A survey of helplines, or a request to one for data | Outside partner |
| 5 | Reappearance after a chokepoint action (P-15 to P-19) | Follow named sites over months, using public records only, with no visit to any site | Outside partner and a safe protocol |
| 6 | P-06 and P-28 against a real editor | Held-out attackers and a second editor | GPU, not authorised |
| 7 | P-03 posting habits, P-35 education | A controlled trial with incident outcomes | Outside partner, ethics review |
| 8 | Anonymity and audience rows of section 3 | Literature searched once on 9 December 2026 (C-120, C-121). Next: images in small private groups, and attribution of open-model output | CPU |

## 6. How to add a path

Open a pull request that adds one row. A row needs these parts, in this order:

1. **Cell.** The stage (S1 to S8) and the scarce resource it takes away.
2. **Claim.** One sentence: what changes, and for whom.
3. **Threat fit.** Which threat in the [threat model](../docs/research/threat-model.md) it addresses, and which it does not.
4. **Pass rule.** The numbers that would count as working, written before any run, with the attacker group held out from tuning.
5. **Strongest counter.** The best argument that it fails, written by you.
6. **Cheapest test** and what it needs.
7. **Sources**, each read and tagged Reported, and your own idea tagged Guess.

A path with no pass rule stays "Not tested" and is not described as working. A path that fails is kept on the map and marked failed, with the scope of the test. Never delete a failed path.

## 7. Rules that kept our own tests honest

- Fix the pass numbers before the first result. Say so when a number moves.
- Tune on one set of attackers and judge on another that the tuning never saw.
- Report the attacker's best result per photo, never an average across attacks.
- Measure the edit, not only the face match, and say which one a number is.
- Test through the processing a platform applies: resize, crop, JPEG.
- Label every claim Measured, Reported or Guess. A source's own numbers are Reported until repeated.
- Check whether sources share authors before counting them as independent.
- Publish failures with the same care as successes.
- Safety: no sexual images, no minors, no real people without consent. See `SAFETY.md`.

## 8. What this page does not cover

Searched once on 9 December 2026, from search excerpts and not full papers, so each row is thin: nude-fake detection specifically (P-39), fingerprints that tie an output to a model (P-37), forwarding limits in chat apps (P-38), anti-scraping measures (P-13) and laws in India, Denmark, France and Italy (P-40). Still not covered: laws in most other countries (Brazil, Canada, Japan, China and others), forwarding of images in small private groups, scraping of one person's photos as opposed to training crawlers, newer tamper-resistant methods for image models, the text of the Australian criminal deepfake law, whether the EU regulation has been published in the Official Journal, a source on the Apple on-device filter, and details of the school and prevalence studies beyond the headline numbers.
