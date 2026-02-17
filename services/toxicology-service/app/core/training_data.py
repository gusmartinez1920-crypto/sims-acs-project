"""
Curated training dataset for QSAR risk classification.

Contains ~40 compounds with known toxicological risk levels,
sourced from EPA, ECHA, and published QSAR literature.

Each compound is stored as (name, SMILES, risk_class).
RDKit calculates descriptors at training time — no hardcoded values.
"""

# Risk classes
ALTO = "Alto (Potencial Bioacumulativo)"
MODERADO = "Moderado"
BAIXO = "Baixo (Sustentável)"

# (compound_name, SMILES, risk_class)
TRAINING_COMPOUNDS = [
    # ── ALTO: Known bioaccumulative / high-concern compounds ─────────

    # Phthalates (known endocrine disruptors)
    ("DEHP", "CCCCCC(CC)COC(=O)c1ccccc1C(=O)OCC(CC)CCCC", ALTO),
    ("DINP", "CCCCCCC(C)COC(=O)c1ccccc1C(=O)OCC(C)CCCCCC", ALTO),
    ("DIDP", "CCCCCCCC(C)COC(=O)c1ccccc1C(=O)OCC(C)CCCCCCC", ALTO),
    ("BBP", "O=C(OCc1ccccc1)c1ccccc1C(=O)OCCCC", ALTO),
    ("DCHP", "O=C(OC1CCCCC1)c1ccccc1C(=O)OC1CCCCC1", ALTO),

    # Bisphenols
    ("Bisphenol A", "CC(C)(c1ccc(O)cc1)c1ccc(O)cc1", ALTO),
    ("Bisphenol S", "O=S(=O)(c1ccc(O)cc1)c1ccc(O)cc1", ALTO),

    # Halogenated flame retardants
    ("TCEP", "O=P(OCCCl)(OCCCl)OCCCl", ALTO),
    ("TDCPP", "O=P(OCC(Cl)CCl)(OCC(Cl)CCl)OCC(Cl)CCl", ALTO),

    # Persistent organic pollutants
    ("Lindane", "ClC1C(Cl)C(Cl)C(Cl)C(Cl)C1Cl", ALTO),
    ("Pentachlorophenol", "Oc1c(Cl)c(Cl)c(Cl)c(Cl)c1Cl", ALTO),

    # Long-chain per/polyfluorinated
    ("PFOA", "OC(=O)C(F)(F)C(F)(F)C(F)(F)C(F)(F)C(F)(F)C(F)(F)C(F)(F)F", ALTO),
    ("PFOS acid", "OS(=O)(=O)C(F)(F)C(F)(F)C(F)(F)C(F)(F)C(F)(F)C(F)(F)C(F)(F)C(F)(F)F", ALTO),

    # ── MODERADO: Moderate-concern compounds ─────────────────────────

    # Shorter-chain phthalates
    ("DBP", "CCCCOC(=O)c1ccccc1C(=O)OCCCC", MODERADO),
    ("DEP", "CCOC(=O)c1ccccc1C(=O)OCC", MODERADO),
    ("DMP", "COC(=O)c1ccccc1C(=O)OC", MODERADO),

    # Bio-based alternatives (moderate lipophilicity)
    ("ESBO", "CCCCCCCCC1OC1CCCCCCCC(=O)OCC", MODERADO),
    ("Dioctyl terephthalate", "CCCCCCCCOC(=O)c1ccc(C(=O)OCCCCCCCC)cc1", MODERADO),
    ("Trioctyl trimellitate", "CCCCCCCCOC(=O)c1ccc(C(=O)OCCCCCCCC)c(C(=O)OCCCCCCCC)c1", MODERADO),

    # Acrylates
    ("Butyl acrylate", "CCCCOC(=O)C=C", MODERADO),
    ("2-Ethylhexyl acrylate", "CCCCCC(CC)COC(=O)C=C", MODERADO),

    # Moderate-concern solvents
    ("NMP", "CN1CCCC1=O", MODERADO),
    ("DMF", "CN(C)C=O", MODERADO),

    # Adipates
    ("DOA", "CCCCCC(CC)COC(=O)CCCCC(=O)OCC(CC)CCCC", MODERADO),

    # ── BAIXO: Green / sustainable alternatives ──────────────────────

    # Citrate esters (bio-based, non-toxic)
    ("TEC", "CCOC(=O)CC(O)(CC(=O)OCC)C(=O)OCC", BAIXO),
    ("ATBC", "CCCCOC(=O)CC(OC(C)=O)(CC(=O)OCCCC)C(=O)OCCCC", BAIXO),
    ("TBC", "CCCCOC(=O)CC(O)(CC(=O)OCCCC)C(=O)OCCCC", BAIXO),
    ("Triethyl 2-acetylcitrate", "CCOC(=O)CC(OC(C)=O)(CC(=O)OCC)C(=O)OCC", BAIXO),

    # Glycerol esters
    ("Glycerol triacetate", "CC(=O)OCC(COC(C)=O)OC(C)=O", BAIXO),
    ("Glycerol tributyrate", "CCCC(=O)OCC(COC(=O)CCC)OC(=O)CCC", BAIXO),

    # Simple bio-based compounds
    ("Lactic acid", "CC(O)C(O)=O", BAIXO),
    ("Succinic acid", "OC(=O)CCC(O)=O", BAIXO),
    ("Levulinic acid", "CC(=O)CCC(O)=O", BAIXO),
    ("Itaconic acid", "OC(=O)CC(=C)C(O)=O", BAIXO),

    # Safe solvents
    ("Ethanol", "CCO", BAIXO),
    ("Propylene glycol", "CC(O)CO", BAIXO),
    ("PEG-200", "OCCOCCOCCOCCOCCO", BAIXO),

    # Natural compounds
    ("Limonene", "CC(=C)C1CCC(C)CC1", BAIXO),
    ("Eugenol", "COc1cc(CC=C)ccc1O", BAIXO),
]
