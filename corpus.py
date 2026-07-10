# -*- coding: utf-8 -*-
"""Representative Malayalam test corpus for vertical-extent / legibility analysis.

The lists are ordered from simplest to hardest for a fixed-height LED strip:
isolated letters barely tax the strip, whereas conjunct+vowel stacks
(traditional orthography) pile ink vertically and fail first. Every experiment
imports either the individual category lists or the combined `corpus`.
"""

# Independent vowels, then the consonants.
basic = list("അആഇഈഉഊഋഎഏഐഒഓഔ") + list("കഖഗഘങചഛജഝഞടഠഡഢണതഥദധനപഫബഭമയരറലളഴവശഷസഹ")

# Chillu letters (word-final pure consonants). Slice guards against stray extras.
chillu = list("ൻർൽൾൺൔ")[:5]

# Malayalam digits 0-9.
digits = list("൦൧൨൩൪൫൬൭൮൯")

# Vowel signs, mostly attached to ka; a few on ണ / സ because those bases are
# wide/round and stress mark placement differently.
vowelsigns = [
    "കാ",
    "കി",
    "കീ",
    "കു",
    "കൂ",
    "കൃ",
    "കെ",
    "കേ",
    "കൈ",
    "കൊ",
    "കോ",
    "കൗ",
    "കം",
    "കഃ",
    "ണു",
    "ണൂ",
    "സൃ",
    "ക്",
    "ഗു",
    "ജു",
    "ശു",
]

# Common conjuncts. In traditional orthography many of these stack the two
# consonants vertically, which is the main threat to low-resolution legibility.
conjuncts = [
    "ക്ക",
    "ങ്ക",
    "ങ്ങ",
    "ച്ച",
    "ഞ്ച",
    "ഞ്ഞ",
    "ട്ട",
    "ണ്ട",
    "ണ്ണ",
    "ത്ത",
    "ത്ഥ",
    "ദ്ദ",
    "ദ്ധ",
    "ന്ത",
    "ന്ദ",
    "ന്ന",
    "ന്മ",
    "പ്പ",
    "മ്പ",
    "മ്മ",
    "യ്യ",
    "ല്ല",
    "ള്ള",
    "വ്വ",
    "ശ്ശ",
    "ഷ്ട",
    "സ്സ",
    "സ്ഥ",
    "ഹ്ന",
    "ഹ്മ",
    "ക്ഷ",
    "ജ്ഞ",
    "ത്സ",
    "ക്ത",
    "ഗ്ന",
    "ശ്ച",
    "സ്റ്റ",
    "ന്റ",
    "മ്പ്ര",
]

# Conjunct + vowel-sign combinations: the worst cases for vertical span, since a
# stacked conjunct also carries a top/bottom vowel mark.
combos = [
    "ക്കു",
    "ക്കൂ",
    "ണ്ണു",
    "ല്ലു",
    "ത്തു",
    "ന്നു",
    "മ്പൂ",
    "ക്ഷു",
    "സ്ഥി",
    "ദ്ധ്യ",
    "ക്ത്ര",
    "ക്യ",
    "ക്ര",
    "ക്വ",
    "ഗ്രൂ",
    "സ്ത്രീ",
    "ന്ത്യ",
    "ശ്രീ",
    "ക്രു",
    "ബ്ദു",
    "ന്ത്രി",
    "ട്ടു",
    "ണ്ടു",
]

corpus = basic + chillu + digits + vowelsigns + conjuncts + combos
simple_ref = "റ"  # user's reference letter
