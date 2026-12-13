# A3. Hoeveel moleculen met vrijwel dezelfde massa zijn er per identiteit?
pools = pool_sizes(data, MASS_PPM, MASS_MIN_DA)
for role, info in pools['roles'].items():
    print(f"\n{role}: {info['identities']:,} identiteiten, gemiddeld {info['mean_others']} andere in het venster, "
          f"{info['share_with_at_least_2_candidates']:.1%} met minstens 2 kandidaten")
    show([{'anderen in venster': k, 'aandeel identiteiten': v} for k, v in info['distribution'].items()])