# Countability of the timing network's Uberon terms

Table: `uberon-network.tsv` (778 rows, one per Uberon node in the timing reasoner's network).
This is the only countability assessment for Uberon terms. It is a first pass, not reviewed:
terms are reviewed when a pilot uses them. For roadmap step 1.4: in the idealised atlas, ONE, FIXED, MEMBER and GROUP terms become
individuals or closed groups. MANY and TYPE terms get no individual.

The method follows `instructions.md`, with one change. The question is asked of one idealised
**human** organism across its whole life, from embryo to adult, not only Carnegie stages 1-20.
Columns and category definitions: `schema/countability.schema.json`, shared with
`classification.tsv`. `variable` = Y when the count varies between normal humans; `sided` was
not assessed here and is empty; `basis` says how each call was reached.

## Counts

| category | terms | of which seeds |
|---|---|---|
| ONE | 254 | 62 |
| MEMBER | 154 | 134 |
| FIXED | 79 | 38 |
| GROUP | 74 | 48 |
| MANY | 41 | 28 |
| TYPE | 176 | 0 |
| **total** | **778** | **310** |

- Countable (would become individuals or groups): 561. No individual (MANY + TYPE): 217.
- Confidence: H 571, M 175, L 32. Variable counts (Y): 19, mostly somite and vertebra groups.

## Where the calls came from

- **EHDAA2 mapping: 202.** These are Uberon terms with exactly one EHDAA2 `hasDbXref`
  (from `build/merged-full.owl`) whose EHDAA2 term has a row in `classification.tsv`. The
  category was carried over. Basis is `EHDAA2 xref <id>`.
- **Latent judgement: 576.** This is 510 terms with no EHDAA2 xref, plus 66 whose EHDAA2 xrefs were
  not used:
  - 9 scope mismatches, re-judged (listed below).
  - 7 harmonised for consistency, and 2 re-judged.
  - 3 terms with two EHDAA2 xrefs: multicellular organism, conceptus, endocardial cushion.
  - 45 had an xref with no classification row. Most of these are EHDAA2 abstract or
    obsolete ids.
  - The basis column gives the xref and the reason, e.g. `EHDAA2 xref … not used: scope
    mismatch`.
- 265 Uberon terms carry exactly one EHDAA2 xref. 220 of those have a classification. 202 were
  carried over and 18 were overridden.

**Cross-check.** `classification.tsv` held an earlier latent pass over these 778 Uberon ids
(removed 2026-12-21, so each term has one assessment; see commit f88e52d). This table was
built independently and then compared against it. The two passes agree on category, and on n for countable categories, in
720 of 778 terms. Two disagreements were adopted from the earlier pass:

- dorsolateral placode → FIXED 2. In human the only dorsolateral placodes are the otic placodes.
- The hand-plate and foot-plate apical ectodermal ridges, and the foot-plate ectoderm, were
  harmonised to MEMBER.

The remaining 58 disagreements are mostly about n, or about TYPE versus MANY (neither gets an
individual). The ones that change the translation are in the review list below.

## Scope mismatches caught (EHDAA2 category not copied)

| Uberon term | EHDAA2 xref | EHDAA2 said | now | why |
|---|---|---|---|---|
| lung | 0001042 lung system | ONE | FIXED 2 | Uberon lung is one lung (left/right subclasses). The xref is the two-lung system. |
| digestive tract | 0000726 gut region | GROUP 3 | ONE | Uberon term is the whole alimentary tube. |
| sense organ | 0001824 sensory system | ONE | TYPE | Uberon term is the generic organ class. |
| pharyngeal arch artery 4 | 0000087 4th arch artery left | ONE | MEMBER 2 | The xref is the left artery only. |
| pharyngeal arch artery 6 | 0000102 6th arch artery left | MEMBER 1 | MEMBER 2 | The xref is the left artery only. |
| bulbus cordis | 0000197 primitive right ventricle endocardium | ONE | ONE | Same category, but the xref is only the endocardium. |
| spinal cord ventricular layer | 0001267 spinal cord lateral wall ventricular layer | FIXED 2 | ONE | One layer of the whole cord. |
| entire embryonic mesenchyme | 0001113 mesenchyme | MANY | ONE (L) | The Uberon term is the totality, an anatomical cluster. |
| cerebellar plate | 0004401 cerebellum roof plate | ONE | FIXED 2 (L) | The xref is a different structure. |

**Harmonised (7).**

- right lung and left umbilical vein → MEMBER 1, to match their EHDAA2 siblings, which were
  already MEMBER.
- diencephalon neural crest → MANY, like the other crest populations.
- midbrain mantle layer and epithalamus mantle layer → ONE, as a layer of a single structure.
- foot-plate and hand-plate AER → MEMBER 2.

**Re-judged (2).**

- pancreas primordium → GROUP 2. Its dorsal and ventral primordia are its subclasses in the
  network.
- extraembryonic cavity → GROUP ~4.

**Broader in time but same count (kept, noted).**

- neural tube: the EHDAA2 term ends at CS12, while the Uberon term persists.
- cerebral cortex: the EHDAA2 xref is the future cortex.
- mouth: the EHDAA2 xref is the oral region.
- roof plate, floor plate of neural tube and neural tube lateral wall (with its mantle layer):
  the EHDAA2 xref covers the spinal cord only.
- lens vesicle → lens.
- endoderm of foregut: the EHDAA2 xref is the early foregut endoderm.
- postcranial axial skeleton → axial skeleton.

## Calls that most need a human check

These are ordered by likely effect on 1.4. Seed terms come first.

1. **lung bud** (seed). Called ONE, the median respiratory diverticulum, as in EHDAA2. The earlier
   Uberon pass said FIXED 2, the left and right buds. The answer decides whether `lung` (FIXED 2)
   or `respiratory primordium` is its parent.
2. **neural crest and its regional populations** (seeds: neural crest, cardiac, cranial,
   mesencephalic, rhombencephalic, diencephalon, telencephalon, spinal cord, hyoid arch crest).
   All are called MANY, so they get no individual. If the atlas needs crest timing, they would
   have to become ONE or FIXED located populations. This is the biggest single policy call.
3. **pancreas primordium** (seed). GROUP 2 (L) here; ONE in EHDAA2 and in the earlier pass.
4. **cerebellar plate** (seed). FIXED 2 (L). The EHDAA2 xref is a different structure.
5. **rhombic lip** (seed). FIXED 2 (L), carried from EHDAA2 "cerebellum primordium". The
   cerebellar and lower rhombic lips run along the whole hindbrain.
6. **pharyngeal arch 5, arch artery 5, pouch 5, pouch 6** (seeds). MEMBER 2 (L). These are
   rudimentary or absent in human. Should they be individuals at all?
7. **pharyngeal arch 7 and 8** (seeds). MEMBER 2 (L). These are fish arches with no human
   instance.
8. **pharyngeal pouches 2-6** (seed). GROUP ~8 (L). Its membership depends on item 6.
9. **teleost vertebra classes** (seeds: predorsal vertebra, non-Weberian precaudal vertebra,
   transverse process-bearing and non-transverse process-bearing vertebra). GROUP (L). These have
   no clean human extension and are candidates to drop or mark as TYPE.
10. **proatlas** (seed). MEMBER 1 (L). It is vestigial in human.
11. **vertebral element 1-12** (seeds). MEMBER 1 (M). The ZFA-derived index is assumed to match
    the human position (vertebral element 1 = C1).
12. **kidney**. GROUP 6 (L). Pronephros, mesonephros and metanephros, each paired, are its
    subclasses in the network. The earlier pass said FIXED 2. The same question applies to kidney
    rudiment, kidney mesenchyme and kidney epithelium.
13. **endocardial cushion** (seed). GROUP ~8 (M): 4 atrioventricular plus about 4 outflow cushions.
    Superior and inferior cushion were made MEMBER 1. The earlier pass said ONE.
14. **ganglionic eminence** (seed). FIXED 2 (M), one per hemisphere. The earlier pass said
    GROUP 6 (MGE, LGE and CGE on each side).
15. **developing cortical layers** (seeds: cortical plate, subplate, preplate, SVZ). FIXED 2 (M),
    one per hemisphere. Should a layer of a paired structure be one individual?
16. **mantle and ventricular layers** (seeds). These are inconsistent in EHDAA2: some ONE, some
    FIXED 2 by lateral wall. They were harmonised to ONE for brain regions and the spinal cord.
    The neural tube lateral wall layers were kept at FIXED 2.
17. **metanephric cap** (seed). MANY (M), one cap per ureteric tip. It could instead be FIXED 2,
    one cap mesenchyme per kidney.
18. **mammary placode** (seed). FIXED 2, marked variable. One pair is normal; extra pairs occur.
19. **trunk vertebra** (seed). GROUP ~17 (M), thoracic plus lumbar. The earlier pass read the
    definition as including the sacral vertebrae (22).
20. **vernix caseosa, brown adipose tissue** (seeds). MANY (M), as diffuse material. If timing
    is wanted for them, each could be ONE.

Non-seed low-confidence calls are mostly teleost or mouse structures absent in human: neural
rod, neural keel, enveloping layer, proamniotic cavity and amniotic fold. Others are fate-map
fields, scheme-dependent groups such as neuromere and segmental subdivision of hindbrain, and
cardiac septum.
