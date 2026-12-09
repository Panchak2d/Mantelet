# Protection survey

This page maps the ways people have tried, or could try, to make a photo harder to turn into a fake image, and what we know about each. It is for researchers and for anyone who comes later and wants to know what was already tried. It covers pixel methods, watermarks, combinations, patches and physical examples, model-level safeguards and hash matching, as of 7 December 2026. The gaps are listed under "Scope limits".

Nothing on this page is a result of our own, except where a claim says Measured. Every source claim is in the [claims ledger](claims-ledger.md) as Reported. No method here protects a photo.

The whole set of paths, including those outside pixel methods, is in the [solution space map](solution-space.md). This page goes deeper on the pixel methods.

## How to read it

"Tested" means we ran it in this project. "Reported" means a paper says so and we have not repeated it. "Not found" means our searches did not find a study. That is not proof that none exists.

## Problems every pixel method shares

These come before any single method. A new design has to answer each one.

1. **The attacker moves last and holds the image.** Published tests report that cleanup steps built from ordinary image processing, or from a generative model, remove several protections (C-055, C-056). Our own run agrees for one method: simple denoising brought the face match back on 18 of 20 photos (C-052).
2. **A posted photo cannot be changed.** A tool that works against today's models can be undone by a model released later. This was reported for face recognition tools (C-057). It is the reason attacker level 5 in our plan matters most.
3. **Protections tuned on one model weaken on another.** The authors of a 2026 paper state this as their starting point (C-058). We have not tested transfer.
4. **Removal can be learned.** One group trained a tool that detects Nightshade changes with 99.98 percent accuracy and removes them (C-059). That work is about art and model training, not face editing.
5. **A theory result cuts both ways.** Adversarial examples are unavoidable for a broad class of classifiers (C-063). That says small changes that fool a model exist. It does not say they survive removal. For invisible watermarks a proof of removal was published (C-060). We found no equal proof for editing protections, and no proof that one cannot exist.

## The families

| Family | Our status | What the sources report | Planned test |
|---|---|---|---|
| Fine random grain, high frequency | Tested on toys: mean survival 0.056 (C-034). Random noise through JPEG 75 kept about 10 percent (C-068) | Not searched separately | Negative control arm in Experiments A and B |
| Pixel adversarial perturbation (PGD, PhotoGuard, Mist, Glaze, AdvDM, SDS and others) | Our `pgd` failed Gate 1 (C-051, C-052) | Cleanup removes many of them (C-055, C-056). One benchmark compares eight of them one at a time (C-065) | Held-out attackers in Experiments A and B |
| Training through transformations | `pgd-jpeg` used one transformation only (C-048) | Robustness depends strongly on which transformations are used in training, over 30 in six groups (C-064) | Experiments A and B, arm `dist` |
| Cleanup inside the training loop (diffusion purification, bilateral and guided filters) | Arm `dist` plans a bilateral and Gaussian denoiser in the loop. Nothing run | Protections trained through random transformations are reported to resist cleanup at a cost per image (C-082, C-084). Bilateral then guided filtering is itself a published attacker (C-083). A diffusion purifier in the loop needs a GPU (C-062) | Experiments A and B, arm `dist`. Diffusion purifier in the loop: Candidate C |
| Image translation disruption (GAN era) | Not tested | Attacks on GAN face manipulation systems. Blurring defeats them in the gray-box case and a spread-spectrum attack evades blurring (C-085) | None. Diffusion editing is the target |
| Frequency-domain and low-to-mid frequency | Not tested. DCT-Shield and Low-Mid are in the bibliography | A face recognition paper reports low-to-mid frequency helps against compression (C-047) | Experiments A and B |
| Transfer across models | Not tested | Reported as the main weakness (C-058). A 2026 paper proposes a fix | Transfer test on a second face model |
| Resistance to diffusion cleanup | Not tested | One group claims a perturbation that resists it (C-062). One source | Candidate C |
| Latent-space and diffusion-guided perturbation | Not tested | Claimed by a 2026 preprint, face focus | None yet |
| Colour-channel changes | Informal test: colour-only noise kept about 2 percent after JPEG 75 (C-068) | Not searched | Negative control arm in Experiments A and B |
| Spatial interference patterns (periodic) | Not tested | Not found | Level 3 attack arm |
| Invisible watermarks | Wrong goal: they trace an image and do not stop an edit | Regeneration removes 93 to 99 percent of a hard case (C-060). A 2026 preprint reports near-zero recovery after diffusion edits (C-061) | Provenance work only |
| Several layers in different orientations (hologram idea) | Not tested | No study found that tests stacked layers (C-065) | Experiments A and B |
| Adversarial patches, adversarial makeup, physical-world examples | Not tested. They cannot be added to a photo that already exists | Papers show printed patches and makeup evading face recognition, aimed at identification, not editing. Transfer to the real world is called hard (C-069) | None for posted photos. Possible for a photo taken with a pattern in the scene, and untested |
| Semantic changes | Not searched in depth | Not found for editing | None yet |
| Warp and geometric changes (flow field, landmark moves) | Not tested | Reported against face recognition and classifiers, white box, 53 to 56 percent success against adversarial training. Denoising not tested. Against editing models: not found (C-090) | Candidate D |
| Identity destruction through the editor's autoencoder (FaceLock) | Not tested | Face similarity of the edited output 0.315 against 0.833 undefended. 0.504 after DiffPure, so partly kept (C-086). One editor, authors' own numbers | Candidate C, needs a GPU |
| Learned attacker (small adapter on the autoencoder, or a trained denoiser) | Not tested | Breaks nine protections in customisation tests, no purifier needed (C-089) | Red team upgrade R1 |
| Making the tool's moderation refuse (MIRAGE) | Not tested | Over 88 percent against closed APIs, abstract only (C-087). Open editors have little or no image moderation (C-088) | None. Closed editors only (C-094) |
| Visible overlays and lower resolution | Not tested | Overlay removal tools exist (C-092). No study of either against editing. Reasoned not to block a repaint (C-095) | None |
| Model-level safeguards (erasing nudity from an open model) | Out of scope for a photo tool | The first method claimed it cannot be circumvented even with the weights. Later papers report fine-tuning and backdoors bring the content back (C-070) | None for the photo tool |
| Hash matching (StopNCII and similar) | Not a protection. It acts after an image exists | The service says an edited image may not match (C-071). Modified images can evade perceptual hashes (C-072) | Reporting and takedown guides |

## Combinations

We found one benchmark that compares eight protections, always one at a time (C-065). We found no study of stacked methods, so there is no evidence either way. Our reasoning, a Guess:

- Layers share one pixel grid and one visibility budget. N layers get a smaller share each, unless the total change is allowed to grow, and then it becomes more visible.
- A cleanup that rebuilds the image can discard every layer together.
- Layers help only if they fail in different ways. A band that survives JPEG and a band that survives blur could cover each other. That is the one case where stacking has a reason to work, and it is testable.

## Other levels, no pixel change

These do not depend on a photo surviving cleanup, and they work now.

- **Report and remove.** StopNCII.org hashes images for adults and the NCMEC service does it for minors. In the United States, removal rules took effect on 19 May 2026 (C-067). They cover identical copies. The StopNCII service says that if a hashed image is cropped or filtered, the original hash may not recognise it, and the new image must be hashed separately (C-071). A fake made from a photo is a new image, so it has to exist before it can be hashed. This is our reading of how hashing works, not a statement from the service. Perceptual hashes can also be evaded by changes that look the same to a person (C-072).
- **Pressure on the tools.** San Francisco sent notices on 17 July 2026 naming 13 apps. Apple and Google had removed some by 21 July (C-066). New apps replace removed ones, according to the same reporting.
- **Model-level safeguards.** Erasing a concept from a model's weights was first claimed to be permanent (C-070). Later work reports that ordinary fine-tuning or a planted backdoor brings it back. We have not looked at whether newer methods fix this.
- **Provenance** (what a photo can prove about where it came from) is not covered on this page.

## Ideas and hypotheses we are considering, 29 November 2026

Three ideas came up while reading and are recorded here with our reasoning. All three are Guesses. We found no study that tests any of them as a way to stop an edit.

**Optical illusions as a protection** (Muller-Lyer, checker shadow, afterimages, colour constancy, simultaneous contrast, ambiguous figures, moire). Illusions are effects of the human visual system. A protection needs the reverse: a change a person does not notice and a model does. Afterimages and contrast effects depend on how an eye adapts over time, and a model that reads a single still image has no such step. Moire is a periodic pattern. A person can see it and a frequency filter can remove it. The one source we found that treats moire, a screen-shooting watermark scheme, handles it as a distortion to survive and not as a tool (C-079). What the idea gets right is the premise of every method on this page: people and models do not see images the same way (C-073). The route that uses that gap is a tuned perturbation, not an illusion.

**Provenance layers** (robust invisible watermark, perceptual fingerprint, cryptographic signature, Content Credentials). This is a different job from prevention. None of these stops an edit. They help afterwards to say whether an image is the original, who made it and what was changed. Here layers have a reason to work together, because they fail in different ways. A signature breaks on any edit. A watermark survives some edits. A fingerprint finds copies. The known weaknesses are in C-060, C-061 and C-072. A fake made from a photo carries none of the original's marks, and a missing signature proves nothing, so the approach helps most when real photos are widely signed and checked. Marks on fakes would have to come from the makers of the generators. The current state of Content Credentials is not yet covered here.

**A watermark repeated across regions, with error-correcting codes.** The design is sound for cropping and for the loss of parts of an image (C-079). It does not help when the whole image is regenerated, because every region changes together (C-060, C-061).

## Directions ranked, 7 December 2026

The test is independence from the additive-removal game of problem 1: does the idea still stand if the attacker can denoise? Evidence is from the ledger. Nothing here is Measured.

| Rank | Direction | Why | What stops it |
|---|---|---|---|
| 1 | Warp and geometric changes (Candidate D, CPU) | Denoisers remove additive noise. A small face warp is not additive. The one thing that would break it is an attacker that undoes the warp. The CPU arm can use the existing differentiable crop and the SFace copy | Evidence is face recognition only (C-090). Visibility is unknown: a warp changes how a face looks, so the human study decides. The face match is a proxy, not an edit. Our alignment uses a similarity transform from five landmarks, which does not undo a non-rigid warp, and we have not checked that |
| 2 | Identity destruction through the editor's autoencoder (FaceLock style) | The only method with a reported partial survival of DiffPure (C-086) | Needs a GPU and a rented service whose terms allow face edits (C-036, C-039). One editor. Not authorised under decision 40 |
| 3 | Learned attacker added to our red team (R1) | It does not protect anything. It tests our claims more honestly. CAT shows learned removal beats fixed filters (C-089). A small trained denoiser, fitted on the tuning split and tested on the held-out split, runs on a CPU | Strengthens the attack side only. If it removes `pgd-jpeg`, that is a finding and not a rescue |
| 4 | Protector trained against a learned purifier (B) | Extends arm `dist` from fixed filters to a trained one | The attacker moves last. CAT and C-059 show learned removal generalises |
| 5 | Moderation triggering (MIRAGE) | Strong reported number | Closed APIs only. Does not cover open models (C-094). Abstract only |
| 6 | Visible overlays, lower resolution | No adversarial signal to remove | Reasoned not to block a repaint (C-095). No study |
| Not covered | Passive detection of fakes | Acts after the fact | Real fakes cannot be made here (SAFETY.md rule 1), so a CPU test would use a weak stand-in |

Reading: only rank 1 is new, CPU-testable and outside the cleanup game. Its evidence is the thinnest of the list. That fits a cheap test and does not fit a claim.

## Open conflict, rechecked

C-061 said VINE keeps near-zero watermark recovery after diffusion edits. The paper's own table gives 24.5 percent under unguided regeneration and 1.6 percent under a guided attack that needs the decoder (C-091). The VINE paper reports detection of 81 to 100 percent for regeneration and edits, but at a fixed false positive rate and not against a guided attack. So the two do not directly contradict each other, and VINE is not shown to be safe against an attacker who has the decoder. The two preprints share two authors. This stays Reported and unresolved. It matters for the provenance track only.

## Further tests under consideration

- **Outside methods as baselines.** FaceShield and IDProtector need a GPU, so they are not part of the CPU experiments.

## Candidates for the next experiments

Each is a plan only. The numbers are fixed in `docs/research/test-plan.md` before anything runs.

- **Candidate A, CPU, one face model.** Equal visibility budget (same PSNR and SSIM) for these arms: single band, low-to-mid luma, three stacked bands, per-channel, and a band tuned over a distribution of transformations with a denoiser in the loop. Attackers are split into a set we may tune against and a held-out set. Pass bar: the existing 50 point drop at attacker levels up to 2, judged on the held-out set. Prediction on record: the single band and the stack do not pass. If no stack beats the single band, we drop stacking.
- **Candidate B, negative controls inside A.** Fine grain and colour-only arms. Prediction on record: both fail. If either surprises us, we report it.
- **Candidate C, needs an outside GPU.** An open editing model with harmless stand-in edits, then diffusion cleanup as an attack. It is the only candidate that measures whether an edit still works, so it is the only one that says anything about real editing harm. The other candidates measure the face match, which is a proxy. Some compute services ban face edits in their terms, so the choice of service limits what can be run (see [compute options](compute-options.md)).

## Scope limits

This page does not yet cover semantic changes in depth, latent-space methods in depth, passive detection of fakes, newer model-level safeguards, provenance, and laws outside the United States. Warp perturbations against editing models were searched once and not found. FaceLock, MIRAGE, TarPro, AEGIS and Anti-Inpainting were read as full text or abstracts only, and their robustness numbers come from the authors.

## Weaknesses of this page

- Several 2026 preprints here have author lists we could not check. Their claims carry less weight than the ICLR, USENIX and NeurIPS papers.
- Three of the ranked directions rest on one source each (C-086, C-087, C-090 for editing). The ranking is our judgement and not a finding.
- The search favoured papers that break protections, because that is how the question was phrased. The one counter-claim we found is C-062.
- Most sources are about art protection, training-time poisoning or face recognition. Face editing is the closest match to our question, and few sources test it.
- The patch and makeup sources are about identification. Their results say nothing about editing models.
