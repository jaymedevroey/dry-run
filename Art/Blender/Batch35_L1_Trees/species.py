"""Species parameters of batch 35: one dict per model (heights and widths from docs/level/L1_block.json and the
batch prompt). See grow.py for the meaning of the keys.

levels[0]: children of the trunk (limbs; leaders at the fork use it too), levels[1]: branches on limbs,
levels[2]: twigs on branches. Atlas tiles: atlas.AUTUMN_TILES / GREEN_TILES.
"""

import copy

TWIG = [12, 13, 14, 15]


def big(**kw):
    """Defaults of a large deciduous tree; kw overrides (nested dicts merged one level deep)."""
    P = dict(
        seed=1, height=14.0, crown_w=11.0, crown_base=3.5, env="ovate", lump=0.20, atlas="autumn",
        rmin=0.006, sides=(12, 7, 4, 3), budget=(12000, 25000), far_level=1,
        trunk=dict(r=0.36, length=3.6, seg_len=0.6, curve=0.05, tip=0.62, flare=0.5, lobes=5, lean=0.04),
        split=dict(n=4, down=(30, 10), env_k=(0.85, 1.0), r=0.62),
        levels=[
            dict(n=3, start=0.65, end=0.95, down=(58, 10), env=True, to_env=True, env_k=(0.8, 1.0), seg_len=0.7,
                 seg_max=16, curve=0.17, up=0.09, r=0.55, out=0.30, tip=0.10, taper=1.0),
            dict(per_m=1.55, start=0.12, down=(48, 12), down_tip=0.3, len=(0.32, 0.55), len_tip=0.5, env=True,
                 seg_len=0.6, seg_max=7, curve=0.22, up=0.06, r=0.55, min_len=0.6, tip=0.12),
            dict(per_m=1.7, start=0.2, down=(42, 14), abs=(0.5, 1.1), seg_len=0.6, seg_max=1, curve=0.30,
                 up=0.08, r=0.65, min_len=0.25, tip=0.35),
        ],
        leaves=dict(levels=(2, 3), tiles=[0, 1, 2], frac=0.85, per=(1, 3), size=(1.0, 1.4), along=(0.3, 1.0),
                    fold=0.2, up=0.25, out=0.35),
        twigs=dict(levels=(2, 3), tiles=TWIG, frac=0.3, per=(1, 1), size=(1.2, 1.7), along=(0.8, 1.0), fold=0.08,
                   up=0.45, out=0.55, shell=0.55),
    )
    for k, v in kw.items():
        if isinstance(v, dict) and isinstance(P.get(k), dict):
            P[k] = dict(P[k], **v)
        else:
            P[k] = v
    return P


def lv(P, i, **kw):
    P["levels"][i] = dict(P["levels"][i], **kw)
    return P


SPECIES = {}

# K02: the large oak behind the terrace, 17 m, crown 22 m. Short massive bole, a broad dome of heavy sinuous limbs,
# still well leafed in olive, ochre and brown (concept_01 top left).
P = big(seed=11, height=17.0, crown_w=20.5, crown_base=2.8, env="dome", lump=0.20, sides=(14, 8, 4, 3),
        trunk=dict(r=0.62, length=3.4, seg_len=0.5, curve=0.06, tip=0.70, flare=0.55, lobes=6),
        split=dict(n=6, down=(50, 8), env_k=(0.88, 1.0), r=0.55),
        leaves=dict(tiles=[0, 1, 2, 0, 2, 3], frac=0.95, per=(3, 5), size=(1.5, 2.1)),
        twigs=dict(frac=0.12))
lv(P, 0, n=5, start=0.5, end=0.98, down=(76, 6), curve=0.14, up=0.07, out=0.5, r=0.62)
lv(P, 1, per_m=1.5, down=(60, 12), len=(0.38, 0.6), curve=0.2, up=0.05)
lv(P, 2, per_m=1.2, abs=(0.6, 1.2))
SPECIES["Oak_Large_Autumn"] = dict(P=P, ids=["K02"], use="Large autumn oak behind the terrace")

# K03, P80: bare trees with a dense fine-twig crown (concept_01 middle, view_B right).
P = big(seed=23, height=14.5, crown_w=13.5, crown_base=3.6, env="round", lump=0.10, sides=(12, 6, 4, 3),
        trunk=dict(r=0.36, length=3.9, tip=0.62, flare=0.45),
        split=dict(n=7, down=(34, 8), env_k=(0.9, 1.0), r=0.52),
        leaves=dict(levels=(3,), tiles=[3, 7], frac=0.03, per=(1, 1), size=(0.7, 0.9)),
        twigs=dict(levels=(2, 3), frac=1.0, per=(1, 2), size=(1.1, 1.6), along=(0.5, 1.0), up=0.5, out=0.5,
                   shell=0.5, fold=0.0))
lv(P, 0, n=2, start=0.8, down=(48, 8), up=0.12, curve=0.15)
lv(P, 1, per_m=2.0, down=(40, 10), len=(0.4, 0.6), up=0.10, curve=0.18)
lv(P, 2, per_m=2.4, down=(36, 12), abs=(0.6, 1.2), up=0.16)
SPECIES["Bare_Large_A"] = dict(P=P, ids=["K03", "P80"], use="Bare tree, fine twig crown")

P = copy.deepcopy(P)
P.update(seed=29, height=14.0, crown_w=14.0, env="ovate", crown_base=3.0)
P["trunk"] = dict(P["trunk"], r=0.40, length=3.2)
P["split"] = dict(P["split"], n=5, down=(34, 9))
lv(P, 1, down=(44, 12), up=0.08)
SPECIES["Bare_Large_B"] = dict(P=P, ids=["P80", "K03"], use="Bare tree, broader crown (view_B)")

# K04, K05, K06, P79, K13: medium autumn trees, three colourings.
P = big(seed=31, height=13.0, crown_w=11.5, crown_base=3.2, env="ovate", lump=0.18,
        trunk=dict(r=0.34, length=3.0),
        split=dict(n=5, down=(32, 9)),
        leaves=dict(tiles=[4, 9, 7, 4, 1], frac=0.8, per=(1, 3), size=(1.0, 1.4)),
        twigs=dict(frac=0.35))
SPECIES["Autumn_Medium_A"] = dict(P=P, ids=["K04", "K06", "P79", "K13"], use="Medium tree, rust leaves")

P = big(seed=37, height=12.0, crown_w=10.0, crown_base=3.0, env="ovate", lump=0.20,
        trunk=dict(r=0.30, length=2.8),
        split=dict(n=4, down=(30, 8)),
        leaves=dict(tiles=[5, 7, 11, 8], frac=0.5, per=(1, 2), size=(0.95, 1.3)),
        twigs=dict(frac=0.7, shell=0.3, along=(0.4, 1.0), fold=0.0))
SPECIES["Autumn_Medium_B"] = dict(P=P, ids=["K05", "K13", "P79"], use="Medium tree, ochre, half bare")

P = big(seed=41, height=11.5, crown_w=10.5, crown_base=2.8, env="dome", lump=0.22,
        trunk=dict(r=0.33, length=2.6),
        split=dict(n=5, down=(36, 9)),
        leaves=dict(tiles=[6, 10, 2, 6], frac=0.85, per=(1, 3), size=(1.0, 1.4)),
        twigs=dict(frac=0.25))
SPECIES["Autumn_Medium_C"] = dict(P=P, ids=["K05", "K06", "K13"], use="Medium tree, olive to ochre")
# P81 and the row on the west bank: tall, narrow, half-bare, ascending limbs (view_C left).
P = big(seed=53, height=14.0, crown_w=10.5, crown_base=2.6, env="ovate", lump=0.16, sides=(10, 6, 4, 3),
        trunk=dict(r=0.32, length=3.4, seg_len=0.6, curve=0.05, tip=0.66, flare=0.4),
        split=dict(n=4, down=(22, 6), env_k=(0.92, 1.0), r=0.6),
        leaves=dict(tiles=[5, 8, 7, 3, 1], frac=0.45, per=(1, 2), size=(1.0, 1.35), up=0.35),
        twigs=dict(frac=0.7, size=(1.1, 1.5), shell=0.3, along=(0.4, 1.0), fold=0.0))
lv(P, 0, n=1, start=0.8, down=(36, 8), up=0.14, out=0.05, curve=0.15, r=0.5)
lv(P, 1, per_m=1.6, down=(40, 10), len=(0.32, 0.55), up=0.11)
lv(P, 2, per_m=1.6, abs=(0.5, 0.9), up=0.12)
SPECIES["RowTree_Tall_A"] = dict(P=P, ids=["P81"], use="Row tree, tall, narrow, half bare")

P = big(seed=59, height=14.0, crown_w=10.0, crown_base=2.6, env="vase", lump=0.18, sides=(10, 6, 4, 3),
        trunk=dict(r=0.33, length=2.8, tip=0.66, flare=0.45, lean=0.05),
        split=dict(n=5, down=(22, 6), env_k=(0.9, 1.0), r=0.58),
        leaves=dict(tiles=[1, 7, 5, 3], frac=0.4, per=(1, 2), size=(1.0, 1.35), up=0.35),
        twigs=dict(frac=0.7, size=(1.1, 1.5), shell=0.3, along=(0.4, 1.0), fold=0.0))
lv(P, 0, n=1, start=0.8, down=(40, 8), up=0.14, curve=0.15)
lv(P, 1, per_m=1.6, down=(36, 10), len=(0.3, 0.5), up=0.12, curve=0.2)
lv(P, 2, per_m=1.6, abs=(0.5, 0.9), up=0.12)
SPECIES["RowTree_Tall_B"] = dict(P=P, ids=["P81"], use="Row tree, tall, upswept leaders, half bare")

P = big(seed=61, height=14.0, crown_w=9.5, crown_base=2.4, env="column", lump=0.2, sides=(10, 6, 4, 3),
        trunk=dict(r=0.30, length=10.5, seg_len=0.8, curve=0.05, tip=0.10, flare=0.4, lean=0.05),
        split=dict(n=0),
        leaves=dict(tiles=[6, 5, 10, 7], frac=0.55, per=(1, 2), size=(1.0, 1.35), up=0.35),
        twigs=dict(frac=0.6, size=(1.1, 1.5), shell=0.3, along=(0.4, 1.0), fold=0.0))
lv(P, 0, n=16, start=0.22, end=0.98, down=(48, 9), down_tip=0.5, up=0.12, out=0.08, curve=0.18, r=0.55,
   env_k=(0.85, 1.0))
lv(P, 1, per_m=1.6, down=(40, 10), len=(0.35, 0.6), up=0.1)
lv(P, 2, per_m=1.6, abs=(0.5, 0.9), up=0.12)
SPECIES["RowTree_Tall_C"] = dict(P=P, ids=["P81"], use="Row tree, tall, central leader, more leaves")

# Back gardens: small trees 4 to 6 m.
P = big(seed=71, height=5.5, crown_w=4.8, crown_base=1.5, env="round", lump=0.2, sides=(8, 5, 3, 3),
        budget=(4000, 12000), rmin=0.004,
        trunk=dict(r=0.12, length=1.6, seg_len=0.3, tip=0.65, flare=0.35, lobes=4),
        split=dict(n=3, down=(38, 8), env_k=(0.85, 1.0), r=0.62),
        leaves=dict(tiles=[10, 7, 3, 6], frac=0.7, per=(1, 2), size=(0.55, 0.8)),
        twigs=dict(frac=0.4, size=(0.6, 0.9)))
lv(P, 0, n=2, start=0.6, down=(55, 8), seg_len=0.35, up=0.06, curve=0.2)
lv(P, 1, per_m=2.6, down=(45, 12), len=(0.3, 0.55), seg_len=0.3, seg_max=6, min_len=0.3)
lv(P, 2, per_m=3.0, abs=(0.25, 0.45), seg_len=0.25, seg_max=2, min_len=0.12)
SPECIES["Garden_Small_A"] = dict(P=P, ids=["back gardens"], use="Small garden tree, rounded, half bare")

P = big(seed=73, height=4.6, crown_w=3.2, crown_base=1.2, env="ovate", lump=0.15, sides=(8, 5, 3, 3),
        budget=(4000, 12000), rmin=0.004,
        trunk=dict(r=0.09, length=3.9, seg_len=0.35, curve=0.05, tip=0.12, flare=0.3, lobes=3),
        split=dict(n=0),
        leaves=dict(tiles=[8, 5, 8], frac=0.8, per=(1, 2), size=(0.5, 0.7), hang=0.5, up=0.0),
        twigs=dict(frac=0.3, size=(0.55, 0.8)))
lv(P, 0, n=11, start=0.3, end=0.98, down=(58, 10), down_tip=0.4, seg_len=0.3, up=0.02, curve=0.2, r=0.55)
lv(P, 1, per_m=2.6, down=(45, 12), len=(0.3, 0.55), seg_len=0.25, seg_max=6, min_len=0.25, droop=0.25)
lv(P, 2, per_m=3.0, abs=(0.2, 0.4), seg_len=0.2, seg_max=2, min_len=0.1, droop=0.4)
SPECIES["Garden_Small_B"] = dict(P=P, ids=["back gardens"], use="Small garden tree, birch-like, yellow")


def shrub(seed, h, w, atlas, tiles, stems=6, frac=0.95, size=(0.32, 0.48)):
    P = big(seed=seed, height=h, crown_w=w, crown_base=0.0, env="round", lump=0.25, atlas=atlas,
            sides=(4, 3, 3), budget=(900, 1990), rmin=0.003, far_level=0, top_margin=0.1,
            trunk=dict(r=0.012 + 0.006 * h, length=h * 0.62, seg_len=max(0.15, h / 6), curve=0.12, tip=0.25,
                       flare=0.0, stems=stems, spread=(12, 40), spread_r=0.10),
            split=dict(n=0),
            levels=[
                dict(per_m=8.0, start=0.2, down=(42, 12), len=(0.3, 0.55), env=True,
                     seg_len=max(0.12, h / 8), seg_max=3, curve=0.25, up=0.05, r=0.6, min_len=0.1, tip=0.2),
                dict(per_m=6.0, start=0.2, down=(40, 12), abs=(0.06 * h + 0.05, 0.12 * h + 0.08), seg_len=0.2,
                     seg_max=1, curve=0.25, up=0.06, r=0.6, min_len=0.05, tip=0.4),
            ],
            leaves=dict(levels=(0, 1, 2), tiles=tiles, frac=frac, per=(2, 4), size=size, along=(0.3, 1.0),
                        fold=0.18, up=0.3, out=0.5),
            twigs=None)
    return P


SPECIES["Shrub_A"] = dict(P=shrub(81, 0.9, 1.2, "green", [8, 9, 8, 8], stems=6, size=(0.4, 0.55)),
                          ids=["gardens", "towpaths"], use="Low shrub, green with a little autumn")
SPECIES["Shrub_B"] = dict(P=shrub(83, 1.4, 1.6, "autumn", [10, 6, 4, 5], stems=7, frac=0.9, size=(0.5, 0.7)),
                          ids=["gardens", "embankment"], use="Shrub, autumn mix")
SPECIES["Shrub_C"] = dict(P=shrub(87, 2.0, 1.9, "green", [10, 8, 10, 9], stems=8, size=(0.6, 0.85)),
                          ids=["gardens", "embankment", "towpaths"], use="Tall shrub, evergreen and scrub")

ORDER = ["Oak_Large_Autumn", "Bare_Large_A", "Bare_Large_B", "Autumn_Medium_A", "Autumn_Medium_B",
         "Autumn_Medium_C", "RowTree_Tall_A", "RowTree_Tall_B", "RowTree_Tall_C", "Garden_Small_A",
         "Garden_Small_B", "Shrub_A", "Shrub_B", "Shrub_C"]