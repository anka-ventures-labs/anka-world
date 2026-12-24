# Beach plants

```sh
python3 tools/sprigs.py recipes/plants/beach/sprigs.json PHOTOS assets/plants/beach --sheet look.png
```

It fetches the four photographs into PHOTOS and refuses any that has changed. Ten seconds, and the same bytes each time (numpy 2, Pillow 13). How the plants are put together stands in
`assets/plants/beach/kits.json` and is written by hand.

How these four were found, and how the next plant can be:

1. Ask iNaturalist's public API for sightings near the place, by kind. Within 6 km of the pier: saltbush 126, sea rocket 79, saltgrass 29, beach bur 4, and not one of the tall
   dune grasses that games put on every beach.
2. Keep photographs under CC0 or CC BY. Many are CC BY-NC, which does not do.
3. Of these take the ones in shade or under cloud, near, with bare sand beside the leaves.
4. Mark boxes of nothing but sand and nothing but leaf, then a line from root to tip for each leaf that lies free.
