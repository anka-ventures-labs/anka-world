# What earlier places taught

Each of these cost hours or was found by a player. Add yours in the change that fixes it: what was seen,
the cause, what to do. The first ones come from Malibu (Wanderlust, a coast road with a
car and a café). Mirasa (homes to walk through) and Veil of the Mandate also build on these engines.

## Looks

- **Gaps make a row of houses real.** Not the windows: the garage before the house, the low wall, the hedge, and the strip of sea between two of them. All of it was in the survey.
- **Test the smallest one.** Doors looked right in twelve pictures. Asked for the lowest of all, the list said 75 centimetres.
- **Players name the parts made by eye.** In one sitting the owner called out hovering boats, a sitter inside a bench, a plastic
  cabin, a still sky and an odd wing mirror. Every one was a stand-in. Nothing measured was on the list.
- **Take the material before the light.** The pier looked wrong in every light until its boards got the
  reflectance read from an overcast photograph with a white thing in it for scale.
- **Haze was hiding the place.** A value left from an older renderer took 0.15 % of the light for each metre. The real one was near a sixth of it.
- **Judge light at four hours.** Noon, low sun, twilight and night, dry and wet. A fix for one hour broke another three times.
- **Colour of light through several steps.** Emission was read as if it were already linear and came out dim and red. Test a known colour through
  the whole chain.
- **Keep data pictures lossless.** A cloud map saved as lossy WebP gave a blocky sky, because its colour channels are numbers.
- **Generated tangents turn normal maps.** Skin and cloth were lit from 90 degrees away until tangents came from the texture layout.
- **Sharpening needs smooth edges first.** An upscaler makes stair steps clearer. Give it SMAA and 4x multisampling.
- **Leaves belong with the solid things.** `ALPHA_ANTIALIASING_EDGE` in a leaf shader sends every leaf to the pass for transparent things. In open scrub that was 3 ms of a 17 ms frame, and with SMAA over the picture nobody could see it.
  Fewer triangles had saved nothing. Switch parts of a shader off while it runs before thinning out what it draws.
- **A photograph from above has shadows and crowns on it.** Drawn on the ground below trees that stand there again, they made it black. Take off a photograph whatever the game draws itself: light, roads, trees.
- **Average what is smaller than a pixel.** Ripples, leaves and boards alias into gravel and sparkle. Widen roughness by the slope that was lost.
- **Mirrors and glass show what is there.** Trim that reflects an open sky in a closed cabin looks like plastic. Let light in only through the measured
  windows.
- **Global bounce light is not free.** Godot's SDFGI broke leaf cards and drew wrong depths on Metal, and VoxelGI was rejected with measurements. The room solver in
  `environment/` costs under 1 ms. Screen-space bounce leaves dark specks on dim linings.
- **Lamps with moving shadows are dear.** Rectangle lights with shadows cost 12 ms in a street of lit windows, a plain lobe 0.2 ms.
- **Do not use a tiled scan for prints and stains.** The repeat shows on an open beach. Place each one.
- **Scans glitter without smaller copies.** Godot makes no mipmaps for pictures it was not told about, so asphalt sparkled from ten metres on.
  `tools/polyhaven.py` writes the setting beside each picture.
- **Do not spread real things evenly.** A stretched scan of a reef lay every 60 m along a beach that is clean sand in reality. Put the aerial photograph under the plan before
  asking for a better model: most of them had to go, and the ones that are there came out of a laser survey.
- **Ask for the whole frame, not for the renderer's own clock.** On Metal its measured time left out most of the work, so boulders that cost 5 ms seemed free. Show and hide the
  thing in turn and take the pace of whole frames, with `lab/pace.gd`.
- **Godot thins by the length of edges.** Scans keep their detail in the relief picture, so a `lod_bias` of 0.2 looked the same and took four fifths off the cost.
- **Invented ground finds what the eye does not.** Ellipses over the photograph looked right and were a third too wide, since blurring draws a foot out. A test with stones
  of known size showed it at once.
- **Ask which plants grow there.** Malibu's dunes had tufts of tall grass, as dunes have in pictures. Of all sightings within six kilometres not one is of such a grass. What grows
  there is flat, silver and green, and it took a minute to look up.
- **A photograph brings its own scale of colour.** Leaves cut from pictures come out in the light of that day. Bare sand beside them has a known brightness, so the light can be taken out.
- **A mat is not a flat bush.** Lit like a dome, a creeping plant was white on one side and black on the other. Its leaves look up, and it has to follow the ground.
- **One direction is not enough for a coast.** Laid along the mean of 2.5 km of shore, the tracks in the sand ran 29 degrees askew at both ends. Pictures looked right. A test that compared
  them with the shore at each place did not. Then a reviewer found that neighbouring stretches still disagreed by 45 cm on a bend, because each looked for its place along a straight line and
  not straight across to the shore.
- **A scan has ruts too.** The first try drew tyre tracks on top of a scan that already had them.
- **Seen from behind.** Signs read backwards and lettering showed through. Walk round every flat thing once.
- **The nearest point smears past every edge.** Where clean cloth ended, its last colour ran on for a centimetre as rays. Take a colour only from straight underneath.
- **Choose pieces together, not texel by texel.** Picking the best of five captures for each point gave confetti. A graph cut that charges for visible seams gave cloth.
- **Continue a pattern, do not paste it.** Stripes are one number, how far through the pattern. Read it round a gap and solve for it inside, and they meet on all sides.
- **A body under loose clothes is a guess.** Two people looked muscular and wasp-waisted for a day. Shoulders were not the fault, the unseen trunk was too thin. Fit one identity to several
  captures, one with bare arms, and check the volume against the stated weight.
- **Cloth that is not drawn must hide nothing.** A shirt ended in a torn edge above the trousers because the trousers still hid it with a part that was left out.

- **A third body finds what two hid.** Trousers hung 6 to 15 cm low between the legs of both captured people, in every picture shown and
  through one review, because nobody else was there to compare with. A generated person of another build showed it, and a search
  window for the bridge of the nose that only fitted two noses, in the first hour. Try a tool on somebody it was not made for.
- **A scan keeps the bad posture with the good cloth.** The bodies were even to a tenth of a millimetre at the joints, and people still
  looked crooked: the unevenness sat in shirts and trousers scanned on people who stood with one shoulder up, and in a stance
  copied from one man. The owner saw it, no test did. Measure every asset against its own mirror image, not only the skeleton.
- **For a clean asset start from the pattern, not from a scan.** A day went into evening out scanned shirts and they still looked
  worn. A sewing pattern hung on the body by a small solver was even, whole and dyeable on the first afternoon, and fits any body.
- **Sew round a thin body, then let it grow.** Panels closed round the real body catch on hands and hips. Round its bones they close
  in seconds, and the body fills them as an arm fills a sleeve. Then ask of each limb whether the cloth goes all the way round
  it: two jackets hung beside their arms with every seam perfectly shut.
- **Judge a garment when it hangs, not when it is sewn.** The first check for a limb in its sleeve looked at flat, folded sleeves and refused five good shirts in a row.
- **Ask of each clean asset what is real in it.** The first clean clothes had cloth, sizes and stitches from memory and looked good, and the
  owner had to ask. The shirt was 10 cm too short and as much too narrow against published sizes, and photographed denim made the drawn one look like paint.
- **Know inside from outside before you push.** Two women's shirts were trapped in the small of the back, because the body drawn in on its bones is so folded that a face's normal lies.
  The winding number knows. It costs five times as much and is needed only until the body is full.
- **A drawn person can be measured like a scan.** Three generated pictures of one person agreed to half a percent, and a body model fitted to their outlines in twenty seconds. What a single
  picture cannot give is size: a height and the scale of a second picture gave it.
- **Ask for the picture that is missing.** Two hours went into guessing the back of a haircut. One more picture from four sides made it real in ten minutes.
- **Judge beside the photograph, in its light, from its angle.** Under a hard sun every fault looked like the light's. In studio light a hair colour was off by a fifth in red, and that could be read off.
- **Hair needs hairs that run through.** Locks carrying cut-outs of a photograph looked chopped however they were tuned, for the cut-out's hairs end wherever the lock bends off them. Drawn hairs from root
  to tip with only colour and shine from the photograph read as hair at once.
- **"Same" can mean that nothing ran.** Two crashed runs left the old files behind, and comparing them found no difference. Check that a run ended well and wrote something before comparing.
- **Let hair grow, do not cut it out.** A shell round the hair with a hairline cut into it had a ragged edge through every tuning. Roots on the skull inside a traced line, and a closed layer that
  comes down to the skin there, had a natural one at the first try.
- **Proportion before surface.** A drawn head was a tenth too small for its body and nobody saw it for hours: it only looked "not quite him". One sheet of girths and the distance of the eyes said so at once.
- **Match the light before the colour.** Hair had been tuned beside a photograph in a light half as bright. Set the lamp by something whose colour is known, skin or a wall, and only then touch a colour.
- **The second person is the test.** Tools that fitted the first one held five habits of his: dark hair, a wall of one shade, a face found from the side, points set by hand, shadows made for black.
  Every one broke on the second, third or fourth, and none could be seen on the first.
- **Ask a model where, and the colours exactly where.** A segmenter at 256 pixels knows hair from skin in any colour, but not its edge. How often each colour occurs in what it is sure of gives the edge.
- **Measure a colour before changing it.** Fair hair looked a third too dark beside its picture. The middle colour was right to 5 %: it was too grey and too even. Brightening it would have been wrong.
- **A curl is not a small wave.** Waves wound tighter blur into straight hair. A thousand short ringlets of two turns on a dense base read as curls at once.
- **Long hair is not short hair made longer.** Locks spread evenly over a head and cut at a length end anywhere: a heap on top and threads below. Begin at the ears, evenly round, and follow each lock up to its root and down to the cut.
- **Put the sewn thing into the picture's pose and measure both alike.** By eye a shirt looked right that was 11 cm too long, and the collar was 69 cm round a neck of 37.
- **Springs stretch, denim does not.** Trousers hung 5 cm low and 28 % too long at the seat. Hold the band where a belt does and let the cloth weigh less: the folds stay, the length becomes true.
- **A check that expects cloth everywhere fails the first short shirt.** Look only where the garment is meant to be.
- **When somebody looks weak, measure the head.** A sheet asked for a head a tenth larger than the pictures showed. The shoulders were right to a centimetre and still looked narrow. `draft.py` now measures the eyes in the pictures of the whole body, and the pictures win.
- **What the check calls `not measured` is what will be wrong.** The tapes were all right, and the complaint was about the one line that had none.
- **Compare the textures too, not only the shapes,** and delete the old output first, or a step that failed counts as `the same`.
- **Colour every kind of lock differently once.** It shows at a glance which one makes the stubs.
- **Look at which points of an outline a fit really uses before tuning it.** Hair before the far cheek was taken for the cheek, and a head was turned 14 degrees instead of 30.
- **When two people change the same function, prove the merge by its results.** Seven heads grown again, compared array by array and texture by texture, said more than reading the conflict did.
- **Look at a body from the side as well.** Every girth and every front width was right, and he had a belly: the trunk leaned back and the hips came forward. Giving the outlines, and the side above all, more say than the girths brought nearly everything within a centimetre at once.
- **A test that fails one time in ten has found something.** Dressing somebody on a thread is safe with a renderer and not with the stand-in that Godot has without a screen. And a script that stops on an error should say which: `grep -q` kept it to itself.
- **A starting point is an ingredient.** New people were fitted from a scanned person's body and held near it, so they came out with some of that person's shoulders and bone lengths, and the faults were blamed on the pictures. The clips were bent towards two scanned people's backs as well.
  Start from nobody (`neutral.py`), hold loosely, and measure how much of the start is still in the result.
- **The average of everybody is nobody's body.** Begun from the model's mean, a curvy woman kept a man's chest, and every tape on her was right to a millimetre. Tapes do not say whose body it is. The model has a number for that: give it, start women from a woman, and look at the bare body before anything is put on it.
- **Look at the body, not at its report.** A check of my own said "one ridge, fine" about a chest that was flat, and it was passed on as good news. Bare, from three sides, beside the last good one: ten seconds, before anything is dressed.
- **Nine tapes on twenty numbers buy a shape that nobody has.** Every girth right to a centimetre, and a man's chest on a woman. Hold lengths to the sheet, girths loosely, keep the shape likely, and let the outline in the pictures do the rest: twice as close to them, and a figure again.
- **Hair that begins before the cheekbones is a cap.** Seen from the front it was hair beside a face; from the side a peak stood out over the brows. Look at hair from the side first.
- **What no mark lies on is free.** Every mark of a face was within two millimetres, and the flesh behind the chin hung seven below it: a long face from the front, in every version. Outlines have to hold where marks do not, and in each view that shows them.
- **A correction belongs to the body it was measured on.** Kept in the settings and used again on another start, it was asked for twice and bent a good body.
- **A clip brings its owner's back along.** Ten people stood with the same raised shoulders and the same back that fell behind their hips: those of whoever was captured. The body of each was right to a centimetre, and still "her posture seems off".
  How somebody stands belongs to them (`bearing.py`, `measures.bearing`); a clip only moves about it.
- **A body that is fitted without its head bows it.** Hair hides the outline of a head, so it was left out of the fit, and the rest was right to a few
  millimetres while the neck came out short and leaning, with the eyes centimetres low. Marks of the face are in the same picture: use them. And stand the
  body with the finished face, not with the model's: the two reach differently far from the joint, and the fit reported 3 mm for a face that ended 25 mm off.
- **An outline that fits says nothing about which skin lies on it.** A profile was matched to half a millimetre by skin from under the chin. Pin some points by
  name, and check them by name.
- **A made-up skeleton has to be as awkward as a real one.** The test body had no bones between hips and spine and stood level, so a correction that
  lost the tilt of the hips passed. Give a fixture the odd bone, the crooked hip and the empty track of the real data.
- **A test that needs more than the check has is no test there.** Eight new ones passed here and stopped the build on GitHub, which has no PyTorch. Keep what can be
  measured with numbers in a module that needs nothing else, and run it once with the big libraries hidden before a push.
- **Measure the finished thing, not the step that made it.** That a number was good in the step before said nothing about what the next one did to it.
  Each fault that somebody finds by eye becomes a rule in `proof.py`, measured at the very end, and a test that breaks the rule on purpose.
- **Look at a hairline from thirty centimetres.** From two metres it was fine. Close by there was a rim of painted roots, a comb of bristles and a black hole at the corner of an eye.
- **A stare is made of light, not of lids.** Eyes looked startled on everybody. The lids were right to half a millimetre; the white glowed evenly, the iris was one size for all, and one looked past the ball into the corners. A shadow under the upper lid,
  whites two thirds as light, irises as large as in the picture and tissue in the corners, and the same face looks at you.
- **A cold run is the only test of one command.** Three people nobody had tuned found in an hour what seven tuned ones had hidden: a kind of hair that was missing, a fringe baked into a forehead, a body as dark as the shadow of a chin, a list in which
  somebody new came first. Keep some input that nobody has worked on.
- **What a picture hides, another sheet shows.** Skin under a fringe was made up from the other half of the face. The sheet with the hair moved aside had it all along.
- **What was set by eye seven times can be read off.** Thirty numbers for a head of hair took days a person. Seven people settled by hand were enough to sort hair into six kinds by six measures, and to see which of the numbers follow
  from the picture. Do it by hand until the values repeat, then write the reader and check it on the ones done by hand before somebody new.
- **Judge a difference as an eye sees it.** Black hair at 42 instead of 35 of 255 is "20 % too light" and nobody can see it. A step that corrects by ratios would have changed a colour that was already right.
- **`print(...) or work()` does the work.** A line that said clothes were kept went on to overwrite them, as `print` returns nothing. What keeps something needs an `if`, and a look at the file afterwards.
- **A body model makes everybody average.** Five women in a row had waists one to two centimetres too broad and hips too narrow, though every girth was within one. The owner saw it at once: "flattened". Measure the outline at every height, not girths at five of them, and move the fitted body to it (`figure.py`). A table that says "within a centimetre" is no proof against an eye that says no.
- **Straight legs flatten a figure again.** Trousers cut in a line from hip to hem hang off the hip like a sack. A knee in the pattern (`knee`) shows the leg. The loose tee did the same above: judge a figure in clothes that lie close.
- **A thing that moves takes its surroundings along.** An ear was moved 36 mm inside a rim of 9 mm, and the cheek folded. It now travels round the head and the skin follows over two and a half times the way. Ask what the largest move is before choosing how soft its edge is.
- **A default for one person is a fault for the next.** The skin step took a fringe over the left brow for granted, as the first man has one. On a woman without a fringe it cut both brows in half, and that was put down to her pictures. Say `fringe` "none".
- **A loose strand is not a hairline.** Seen as hair, it made whole locks grow out of the cheek. What is narrower than 22 mm is left out before locks are rooted.
- **Hair at the nape is not neck.** A silhouette showed a neck of 15 cm, and the neck was 12.5. Three ways of forcing it wider each made a ridge before anybody asked whether the number was right. The one that was kept passed from the front and gave another man a goitre from the side. Look at a changed part bare, and from every side.
- **A chain of steps must stop at the first that fails.** One was killed for lack of memory and the next went on with yesterday's file, which looks like success.
- **Smoothing eats waves.** Four gentle passes over 26 points left a third of a wave of six points. Smooth the correction, not the lock.
- **Hair seen from inside is not hair seen at its rim.** A normal turned away reads as a grazing view, and the strand mirrors the whole sky in grey.
- **A cut edge is no outline.** Where hair runs out of the picture, a fit takes the border for its shape and grows horns.
- **Points everybody has beat outlines.** A round nape says nothing about distance. Two ears do.
- **Give a running job its own copy of the code.** Editing beside it broke three runs and left a half-written picture that failed much later, somewhere else.
- **Look whether a setting's name is taken.** A new setting `even` met an old one of 60 in one garment's file and blew the blazer up.
  A share is now refused above 1, and a garment that moves further than a correction can is left as it was.
- **Take proportions from a survey, not from a person or by eye.** A blend of four faces kept a heavy man's cheeks and a small woman's
  skull. Six head measures of people of the wanted build put that right where turning the shares did not.

- **Far things need the air before them.** Hills without it stood like cut card, however good their colour. With the sky's own scattering they were ten kilometres away.
- **A thousand balls are not a hillside.** Bushes drawn as single lit balls looked like pebbles from afar. Scrub closes: light it nearly as level ground, and darken the ground under it.
- **The end of the survey is a hole.** Past the box lay a brown void, and from a high road one sees it at once. Coarse heights and a satellite's picture fill it in an hour.
- **Godot turns the normal of a back face round by itself** where a shader has `cull_disabled`. Doing it again (`if (!FRONT_FACING) NORMAL = -NORMAL`) draws hair, leaves and cloth black from behind. Only a closed
  part that a mirror turned inside out wants it. Four squares facing four ways, drawn once, settle which case it is.
- **A cloth that writes `ALPHA = 1.0` is not solid.** The Compatibility renderer sorts such a shader with the see-through things. Its early depth pass, which would
  save it, is switched off on Apple, Adreno, Mali and PowerVR chips, so on phones and Macs the white sheer covered the grey drape before it. The software renderer
  of a cloud machine has the pass and showed nothing wrong. Give solid things a shader without `ALPHA`, and look at pictures from a real chip.
- **`BAKE_DISABLED` does not keep a lamp out of a VoxelGI.** Its bounces were in the lightmap already, came a second time, and rooms lit by lamps were up to 1.6 times as bright. Set
  `light_indirect_energy = 0` as well.
- **Contact shading draws a dotted line round every edge in the Compatibility renderer.** Godot's `ssao_enabled` is fine in Forward+. Turn it off where `RenderingServer.get_current_rendering_method()` is `gl_compatibility`,
  and look at pictures from both: a browser's never had it, so only the desktop's Compatibility pictures looked wrong.
- **One glaring spot can take the range of a whole picture.** Light in eight bits shares one scale. A few texels beside a lit strip were 51 where a wall is 0.03, and the ceiling kept six codes of 255: grey patches with hard edges, in four homes before
  anybody saw it. Ask how much one code changes an ordinary wall, not only the brightest place. `tools/roomlight` has `knee` and `check` for it.
- **Baked shade is too deep under cards.** Rays that start under a layer of hair hit it at once, and the head turns black in spots. Give shade a floor there.
- **What is drawn nearer than it is bends between its corners.** A far road squeezed toward the eye rose above its own cars, and only from far enough up. Give long pieces corners close together, and paint what lies on one plane in order instead of stacking it in steps.
- **Move the eye before you call a backdrop done.** From where it was made everything fitted. From 8 m aside the painted skyline stood in front of the fields. Put a loud colour in place of the sky, and holes show themselves.

## Motion and feel

- **Between two frames blend points, not a turn and a way.** Where a bone's turn is told about the feet, half a turn with half a way throws the hand aside: 22 cm here, unseen in still pictures of whole frames. Look between the frames too.
- **Look at how a recorded motion begins and ends.** Motions of one set are said to share a stance, and one of them held a hand 79 degrees off it. Measure that for every bone, and lead over the ends.
- **Move bodies every drawn frame, not every physics tick.** At 55 frames a second a 60 Hz tick made clips change 20 times in two seconds and speed swing between 4 and 8 m/s.
  Test at 30, 55, 60 and 144.
- **Feet stand on what is drawn.** A height rule and the drawn slab differed by 3 to 21 cm. Bake the footing from the drawn mesh.
- **Ask a photograph for its date before asking it anything else.** The newest one of Malibu's beach, sharper than all others, showed ash where a row of houses had stood: it was taken after the fires of January 2025.
- **An empty place is a wrong place.** The beach had been measured to the decimetre, sand, stones, wrack and tide, and looked dead. A survey from the air shows how many people come and where they sit: near the dry edge and in clusters. Half of what lies there is within 1.8 m of the next thing, on a beach a kilometre long.
- **Whoever is set down later has to think of who is there already.** Everybody was solid, by the test's own radius, and still a trip saved on the empty sand at night went on at noon inside a ring of chairs. Save on every such place,
  load at another hour, and walk away with the game's own walker.
- **A right plan can stand at wrong heights.** Malibu's waterline agreed with the aerial photograph to a few metres while its road stood 2.3 m above the sea and the real one 5.5,
  and its sand fell to a flat bed that nobody had measured. Lay a few cross sections from a laser survey over the drawn ground before building on it.
- **Move the ground, and what kept its own height floats.** Umbrellas in Malibu got their height when a player came near. The bake that carried them into the native game had no
  player, so they hung at road level, unseen while the sand was nearly flat. Look for numbers where there should be a question to the ground.
- **Waves have to fit the depth.** Swell drawn for a steep bed laid a real, flatter one bare in patches far from the sand. A trough takes a share of the depth at most.
- **The surface of the sea is not ground.** Stones laid on it hung up to 1.1 m over the bed, and every picture looked right. Lay on the ground that is drawn and test the whole
  lower side of a thing against it. When measured things then drown, the bed is what was invented.
- **People do not move backwards in time.** Getting into a car is not getting out reversed. Watch footage, count seconds, then use captured motion.
- **Ease the hand, not the key.** Keys drive a target, the wheel and the view follow.
- **A camera should feel ahead.** Cutting between near and far at each obstacle was the most disliked thing in the café. Use `camera/boom.gd`.
- **A person who is in the way steps aside, and so do two of them.** Walkers that reversed on contact locked for good after half an hour. Run crowds for 30
  simulated minutes and count turns.
- **Never trap the player.** When a thing moves in an update, an older save can stand inside it. On load, step to the nearest open place.
- **Two polite cars wait for ever.** A departure that waits for a gap needs a plan for the car that is already beside it.
- **Nobody enters a junction without room behind it.** With one car standing in the middle, a town locks within two minutes. Plan as far as the next place to stand, and
  count everybody who was let in before, from every side. Count those too whose front has gone on and whose tail has not: one car on a side branch of 3 m closed a ring
  round a whole block.
- **Give a recovery a run-up.** A reset beside the goal counted as an arrival on the wrong side of the road.
- **Blend shapes need whole normals.** Godot cannot store a normal of zero length, so a shape stored as a difference darkens the whole face at every blink.
- **Closing a loop by drawing the end toward the start brakes every walk once a cycle.** Look for the best loop and share the gap out over all of it.
- **Measure a contact after it has settled.** A hand read as 80 mm inside a thigh was a hand still on its way.

## Sound

- **Synthesised sounds are heard as fake at once.** Recordings, placed by dB(A) at the ear from published measurements.
- **Tie a sound to what is drawn.** The step when the shoe lands, the pass when the car is nearest, the breaker when the swell breaks.
- **A shore is a line, not a point.** Distance to the nearest water made the sea as loud behind a cliff as on its edge. Count each stretch of shore, with what the ground between takes from it.
- **Compare steps with no steps.** Steps that grow along a way over the ground looked thorough and missed a hill 14 m high. A slow version that takes every metre tells at once how good the quick one is.
- **Look at the mix as well as at the clip.** `AudioEffectRecord` on the master bus and a spectrogram of 20 seconds showed a chirp every 4.7 s and a whistle that wandered: the wind had been recorded at a living room's
  window. One loop is heard again and again, so take one with nothing in it that anybody could recognise.
- **Silence is a state.** Pause, mute, teleport and a despawned car each left something playing or remembered.

## Leaving

- **Work that nobody needs any more can keep a game from quitting.** After `wait_for_group_task_completion` helpers of the group may still wait for their turn, and Godot 4.7.2 then waits for ever. Call `threads.gd`'s `settle()` when the tree is left,
  and wait for every task, above all for a lambda. Three thousand tries to catch it by chance found nothing; reading the engine's source for the lock that both threads held found it in ten minutes.
- **A freeze that comes once in fifty runs comes once in four on a crowded machine.** Run six of the same test side by side on four cores. `anka_country` then hung in 71 of 262 runs without the repair and in none of 298 with it, which is a proof where fifty clean runs one
  after the other are not. Count as hung what has said OK and then used no processor time for four seconds: a slow run is not a hang.

## Speed

- **Count each frame once.** A timer that counted two frames as one blamed 8 ms on mirrors that cost nothing. Use `lab/pace.gd`.
- **Swap one thing at a time.** 3.6 ms in the driver's seat was one shader working out each window twice. Fewer triangles saved 0.3 ms.
- **Look at draw calls after adding a second face.** Backs meant for road signs also went on 981 contact shadows and doubled the café's count.
- **A busy Mac lies.** Under heavy swap Metal timed out, frames came back black and tests hung. Repeat on a quiet machine before
  believing a failure or a saving. Run one job on the graphics device at a time.
- **Release the importer's data.** Freeing the glTF state as soon as the scene exists cut the peak by 134 MB for one model.
- **Reading a picture back is a wait, not a copy.** `get_image()` on a 1280 by 720 view cost 26 ms a frame on an M2, nearly all of it waiting for the card and turning formats. Asking for
  the bytes and taking them two frames later costs nothing that shows.
- **Compare like with like before blaming the new part.** The streamed game ran at half the speed of the window beside it, because it was driving and the window stood still.
- **What is loaded only while somebody holds it is loaded again and again.** Parked cars came near one by one, and each first of its kind was read anew because the last one had just gone. Keep one of each.

## Tests and builds

- **Jolt counts every triangle in `intersect_shape`.** A car asked for 64 shapes around it, got 64 triangles of its own hull and drove past people as if nobody stood there. A street does the same to a blast. `Blow.around()` puts aside what fills the list and asks again.
- **A test that says OK may have looked at nothing.** The range's `--break` with a grenade had ended in a script error for days and passed. Print what was seen, and count it.
- **Godot leaves with 0 after a script error.** Look for `ERROR:` in the output and for a line that says it passed. `tools/play/check.py` does.
- **An awaited test that breaks hangs.** Always bound the time.
- **Test in a copy with its own user folder.** Or a test writes over a real trip.
- **A trimmed copy hides needs.** A test passed by hand on the full game and failed in the runner, which left out the scenery.
- **Black pictures pass by eye in a folder of fifteen.** Let `verify_views.py` refuse flat, equal and mismatched ones.
- **Old caches come back.** An older scenery cache drew the browser's car inside the new one. Let a build refuse what it cannot use, and write
  the hash of the recipe into the result.
- **Test the packaged app.** Data that the export filter leaves out works in every other run.
- **Two settings make a Mac picture sharp,** one in the project and one in the preset. With either missing the app is stretched, and the editor does not show it.
- **Let dice build the test worlds.** Walking and measuring passed every test their author thought of, and two reviews still found nine and
  seven faults each. Random rooms, steps, cracks and doors, off the grid and at odd frame rates, found more in a minute.
- **A second opinion must not share the assumption.** The checker for furniture also let people in within a metre of the entrance, so it
  agreed that they could come through the wall. Write the check from what is true, not from how the code does it.
- **Never judge from the nearest cell alone.** Rounded to a grid, a point on the floor can lie in the wall, across a crack or a step higher.
  Look at the cells around it and test the way there.
- **Check a thing against the world, not against itself.** All house walls faced inwards, and pictures still looked like a town. A test compared their winding with their
  own normals, which were wrong as well. The one that holds asks whether there is a house behind the wall and a street in front.
- **Run a crowd for half an hour, with nobody allowed to vanish.** Traffic that passed for 150 seconds locked a whole town after eleven minutes.
- **A fault can hide another one.** Cars that vanished in plain sight kept a town flowing. Once they stayed, it locked. After a repair, run the long checks again.
- **Set it once and look again.** Each trial drew the light every frame, as games do. A place with a fixed hour set it once, and its shade was black: the sky had been
  read before its table was drawn.
- **Switch things off one by one.** Brown walls in the rain were blamed on the land's colour for a day. Grey cards in an empty world, and taking away one light after another, found a
  fixed fill of sunlight that stayed when the sun went.
- **Read what is left behind at exit.** Each car in traffic left two lamps in memory that it never used. Only the list of leaked objects showed it.
- **A tool that empties its output folder will one day get the wrong one.** Remove only what the tool itself has made, and know that from a mark in
  the file. Going by the name alone still deleted somebody else's `town.json`.
- **A path may be clear and the car on it not.** A line went round every house, and the body of the car cut the corner through one. Sweep the
  body, not its middle.
- **Test the ends.** Trips to a point 10 m into a street always arrived. Trips to the end of one never did, and called for rescue again and again.
- **Build the second town mirrored.** The same quarter turned, on a slope and with traffic on the left finds what one tidy grid hides.
- **Read what is drawn, not what should be.** A test of steering worked out the right angle by itself and compared it with itself. It passed with the steering taken out.
- **Take each optional thing away.** "Leave out what a car lacks" stood in the manual before anybody had left something out. A reviewer did, and four cuts broke the car.
- **A file of numbers says what they mean, somewhere.** A height model may hold feet, tenths, or keep its holes in a second file. The first version of a reader took all of them for
  metres, on a model where that happened to be true. Read unit, scale, offset and mask, and refuse a unit that you do not know.
- **A failed comparison can take the computer down.** A test compared two maps of 763,000 bytes with a function that writes out the difference. They matched for weeks. When one
  changed it took 11 GB, in each of four parts running side by side, and the machine restarted. Ask large data only whether it is equal, and stop side by side runs when memory is low.
- **Showing one line of a log hides the rest.** Two tests printed errors into a file of which only the line with PASS was shown. Look for errors in all of it.
- **What cannot be read must not be written over.** A save lost one entry, the game stopped halfway through reading it, and twelve seconds later saved over the rest. Fill in what
  is missing, keep what is not understood, and put away what is damaged.
- **An exception for walking off made a question about standing blind.** Whoever is too near a wall may step away from it, so a test of one point, which goes nowhere, always
  passed. People got out of the car into walls and into other cars.
- **Ask again after the wait.** Between the key and the dark screen the driver had got out, and the car was set down on them.
- **A tolerance is only as wide as what comes after it.** A car on its way round another could end 50 cm beside the lane, and the rule for waiting left 42. It stopped beside the car that it wanted to pass.
- **A step in the data is a step under somebody's foot.** One centimetre between two sources of the same ground made people stumble as they got out of the car.
- **Skipped starts are failures.** 126 runs of 150 were reported as all of them, until impossible starts were counted too.
- **Break the check, not only the code.** A test said that every credit was held, and passed with a false maker in it. Ask of each promise which false thing it would let through.
- **Let a handler call back.** Rounds were counted right through thousands of random runs, and doubled as soon as a game pulled the trigger from one of the gun's own signals.
- **Ask the thing to meet what it is aimed at.** A pole swing with good numbers passed beside its target, and through anybody who stood near.

- **What fills a gap must not show.** The dark block that stands in for a missing cabin came 4 cm through the doors of one car of five, which looked like a car with black doors.
- **Paint shows a dent of a third of a millimetre.** Thinning at 0.8 mm was invisible on every other surface.
- **Look at a thing from every distance that it is seen from.** At three metres the paint of a car was perfect. At eight its lighter copy let scraps of the inner panel through as black specks.
- **Glass in one mesh is drawn in the order of its triangles.** From outside, the far windows of an empty car were drawn over the near ones and looked like shards. They are left out.
- **Large triangles smear.** Shade is stored at corners. A door of two triangles spreads the dark of its gap over the whole panel, and a pane whose corners are hidden counts as hidden.
- **A video that says nothing about its order is held back.** H.264 without `max_num_reorder_frames` makes a browser keep five pictures, a sixth of a second. The low delay setting of the
  encoder writes it down.
- **Look at the whole screen, not only at the place.** A line down the middle of the picture was the credits, one letter wide, beside a key sheet that thought it was open. Every test read
  words and sizes and passed. The first picture with the interface on showed it.

- **A shader may read the wrong name and say nothing.** Godot takes a uniform for a local or parameter of the same name, also from an included file. With another type it does not compile. With the same type it draws with
  the wrong number. `tests/shader_names.py` looks for such names.
- **Types are for threads as well.** A test crashed once in some fifty runs, in a function that only reads. Where Godot 4.7.2 does not know the types in `a - b` it notes how to do it the first time the line runs, in the script all threads share,
  and a second thread that comes in that moment calls an address that is not there yet. Three thousand functions of one untyped line, each called by eight threads, failed in 2 of 6 runs, and in none of 6 with types. In whatever `add_group_task` runs,
  give a type to all that comes out of a Dictionary, an Array or a call on a plain Object. The crash report of macOS named the place: `otool` shows a call through an empty register. It is [godotengine/godot#124010](https://github.com/godotengine/godot/issues/124010), and a fix is under way there.
- **Without a screen, threads may not make meshes.** Godot's stand-in renderer loses count of them, and a test fails once in ten runs. Make the arrays on other threads and the mesh on the first.
- **Work on other threads may not run in a node's own method.** Godot refuses to free an object while one of its methods runs elsewhere, and what it lent may be gone. Hand a static function copies and things that are counted.
- **A bridge is two places on one spot.** Whatever asks by x and z alone gets the wrong one: getting out of a car, its handle, railings, other cars. Pass the height, and test each on the deck and below it.
- **Two points a centimetre apart have no direction.** Bends measured from neighbour to neighbour slowed a whole highway to 25 km/h, and nobody saw it as an error. Measure over metres, and look at the speeds.
- **An invented place has to obey what real places obey.** A test road that leaned with its hill was not found, rightly: roads are cut level.
- **Packed arrays are shared, not copied.** In GDScript `var mine := other.y` and a write to `mine[0]` changes both. A ground lost its valleys when the town wrote its roads into "its own" copy. `duplicate()` before the first write.
- **A mesh asked for its arrays asks the graphics card.** On another thread that waits for the first one, and if the first one waits for the thread, the game stands still for ever, and only with a screen. Keep the arrays from before
  they became a mesh, and wait with `Threads.finish()`.
- **Forward+ can wait for ever for a shader that is not in the cache.** The game stands still with an idle processor. Godot has one worker for each core, all four waited for the same new shader, and compiling it needed a free one. A changed blank line in a
  shader was enough, and with a warm cache it never happens. `worker_pool/max_threads=16` under `[threading]` in `project.godot` cured it. More cores make it rarer, not impossible.
- **Two that touch need one answer between them.** Hills gave way to each of two neighbours, one cell short of its edge as usual, and stood up as a wall exactly on the line between them. Ask about all of them together.
- **Look only as far as one looks.** A car slowed down for a tight turn a kilometre ahead, since the first turn on its way was counted before the distance was. It crept there at 9 km/h, and every other test drove past no such turn.
- **A test that saves finds what the last one saved.** A measurement began where an earlier run had ended. Give each run a folder of its own and take it away.
- **Tests that know numbers find nothing.** After the road was widened a dozen tests failed on coordinates, and between them three told of real faults: a charger that no longer knew its car, a car that thought itself stuck while its
  driver was getting in, a stop too close to the end of the road. Write tests in terms of the kerb and the lane, and only the real ones are left.
- **A place measured anew has old trips in it.** After a road was widened a saved player stood inside a fuel pump, and a saved car had its door against a parked one. The test of old trips had passed, for it saved them with the new
  game. Keep real files that the last release wrote, write into each save which layout it belongs to, and move everybody the way the things around them were moved.

## Sources

- **A map of houses is years old.** Along one beach road several houses were gone and seven stood on no map. The laser knows: an outline without height is gone, a height without outline is new.
- **What stands high lies beside itself on the map.** The outlines of a light station on a rock were 5 to 7 m off, all the same way, since whoever drew them had a picture taken at an angle. The laser saw no roof
  where the map had the house, and it was nearly written off as hidden by trees. Move the outline before giving up on the survey.
- **A bare slope fits a shed roof to three centimetres.** How well a shape fits says nothing about whether anything stands there. A house under trees had got its roof from the hillside between them, 9 cm off, which looked better than any real one beside it. Ask first what the survey itself calls soil, and how much of the outline stands over it.
- **A measure of a whole house condemns it for one tree.** An inn 50 m long was thrown out for a redwood over its end. Judge what is left when the tree is gone.
- **Look at what was seen beside what was made, the worst first.** Four roofs began under the ground and ten new houses were trees. All tests had passed, and one sheet of pictures showed both in a minute.
- **Cleaning once may uncover more to clean.** Half a palm stood on a roof because the other half, higher still, was cut off after it had been judged. Repeat until nothing changes.
- **A pattern that is fine on the ground is a flaw on a wall.** Shade sampled in a small pattern looks soft underfoot. Read for a wall it became dark streaks two metres high, and was first taken for dirt, then for the house's own
  shadow. Average over exactly one repeat of the pattern.
- **Registers of houses are registers of people.** Footprints came with addresses and tax data in the same file. Take ring and id in the request itself, so that the rest never reaches the disk. Here it had, and a note said it had not.
- **A map carries the names of those who drew it.** Ask for it without them (`out;`, not `out meta;`), before it goes into a public repository.
- **What a survey sees is not always what it says.** It called a bridge a row of tall trees and a cliff a forest. Look at the tallest things first.
- **A bird 80 m up is a tree to a laser.** One echo on a bare ridge became a redwood that could be seen for miles. `growth.py` drops columns that no tree could be.
- **What no instrument has seen is still a decision.** Neither laser nor photograph sees the floor of a wood, so for months it was the grey of the open ground beside it, and the most beautiful stretch of the road looked unfinished.
  Say that it is a guess, take from others who counted what grows there, and put it there.
- **A scan with one dark spot is a grid.** The spot marched up the hill in rows as soon as nothing covered it. Look at a new ground bare, from a walker's height, along a slope.
- **What lies past the edge of a map is a decision.** A texture repeats its last value there, and a rock at the edge became five kilometres without sea. Say what is beyond, and look at a survey that ends in the worst place.
- **A rule of towns is wrong in the open.** "All that touches a pavement is as high as it" holds for a block. In the country everything touches.
- **What is let go is still held by somebody.** A rig kept every material it had ever lit, and a ride stood in a town that was gone. Hold loosely, and test the jump to a far place, not only the drive to the next.
- **A failure must have an end.** A stretch that could not be read left a road into nothing. Break one file on purpose in a test, and decide what the player sees.
- **The map's bridge is longer than the bridge.** People draw it from sign to sign, and the ground beside its ends was dug away. Take the length from an inventory or a survey.
- **Public books know every plain bridge.** Year, spans, widths, down to 6 metres long. Measure by hand only the ones that people come to see.
- **The map's road is beside the road.** Up to 8 m in the hills. Lay it over the photograph before anything stands beside it.
- **Follow the paint, not the edge.** From above a verge looks like asphalt, and a road found by its edges lay 2 m off for a kilometre without looking wrong. Its yellow line is one thing only. Pull the road straight beside a ruler: then it shows.
- **What is seen ends somewhere.** Past the last place where a line was seen, its correction went on for 300 m as if it had been. Let it fade, and test with a picture that ends too soon.
- **Test at both ends.** Sampling every four metres looked right along a kilometre and missed the corner in the last three, where a junction comes.
- **A photograph from the air counts cars.** Where they stand, which way they lie, how many drive. Read them off before you invent any.
- **Local beats beautiful.** A sky from elsewhere is fine as light. A building from elsewhere is wrong at a glance.
- **Expiring addresses.** Dated map snapshots vanish. Keep the original bytes and their hash.
- **The map gives the plan, not the sizes.** Of 464 streets in five towns ten had a width, and in Saigon 8 of 149 houses had a height. Count the guesses and replace the ones in view.
- **Cut the map at the box.** It hands out whole streets, and one ran for kilometres past the edge.
- **Terms decide first.** The most detailed free cars forbade passing them on, or were another model year.
- **A free licence can be a mistake.** A model may be offered as open by somebody who does not own it. Parts named after another car or a game, or an interior of another make, leave open where it came from. Take one whose origin is clear.
  Leave it, however good it looks.
- **Published sizes find the maker's slips.** Of five shared car models none had the right height and width at once. One was too low by a tenth.
- **A car, and most things, can be built from pictures and published sizes.** Cameras first, then lines, then surfaces. See `tools/vehicles/README.md`.
- **A free licence is only as good as who gave it.** A model with a clean label carried the file names of a well known game. Read the names inside every file, and what cannot be
  proved is not used.
- **Marks hide.** Makers' names sat on hand stops, magazine floors, grips and in normal maps alone, and one was smeared and not gone. Draw every side near, in light that does not burn out.
- **A test script that does not compile can still print OK.** Godot went on with what it had, no check ran, and the last line said all is well. Look for `ERROR:` in the output before the word OK.
- **Right numbers can play flat.** Bullets, kick and drop were within a percent, and a sniper shot felt like a click. What was missing lay between: the wait, the wander, the eye that loses the picture, and something to see where it
  lands. Film the whole act from the player's eye, not the parts.
- **Let the player see the hit.** A bolt that works itself after the shot takes the eye away just when the bullet arrives. It is worked when the button is let go.
- **Play it wrong.** The range passed every shot it was told to fire. By hand a gun put away while firing went on by itself, and a late click threw out a live round. Feed a test the keys and the mouse, too early, too late and in the
  middle of something else.
- **Hands can be read from photographs.** Millions of public-domain pictures have captions to search, and a free finder gives 21 points of a hand. One picture is wrong by some ten degrees a joint and may make up hidden fingers. Look
  at each, throw out the bad ones and take the middle of many. That beat closing a fist by eye.
- **If no real hand holds it like that, the thing is wrong.** Three weapons would not sit in the hand. A crossbow had wings where the hand goes and a minigun a hoop from a film. Real pictures showed it at once.
- **`TriangleMesh` drops small triangles.** In metres most of a gun's are too small for it and rays go through. Give it centimetres.
- **A headless `MultiMesh` keeps nothing.** A test that reads its places back proves nothing. Test the numbers before they are written.
- **Weigh again after something gave way.** A wall on its last two bricks stood, because the load was looked at once. And when each brick hung on one neighbour only, three shots brought all of it down. Load goes over every joint
  that leads to the ground, and is looked at until nothing gives.
- **Ask what makes a check fail.** "Every gun breaks things" passed for a stun gun that hit nothing, because crates cracked while they settled. A check looks at what was aimed at, and first that it was whole.
- **Run a test with threads forty times.** One run in twelve failed. A thread was inside a function of the thing that was being freed. What runs beside the game is static and gets all it needs handed over.
- **Test sizes far apart.** Joints were measured on shapes shrunk by two in a hundred. At 0.6 m nobody could tell, at 1 m nothing held together.
- **Many shapes on one body: change them out of the world.** Taking 580 bricks from a standing wall cost 61 ms, for the engine made the body anew after each. With the body out of its space meanwhile it cost 3.
- **Look at the fixes too.** Pushes were capped one by one. Once all blows of a frame came together, a shotgun threw shards at 84 m/s. The second look found it, the tests did not.
- **No error is not a pass.** A test of the tests looked for `ERROR:` and called a crash "missed". Ask for the OK line and for no error.
- **Count, do not remember.** A note said six long cracks and four short ones. Unrolled about the hole the photograph had five and five. Write the number down while looking, with the address beside it.
- **Outside of its own update a skeleton tells of the clip, not of the body.** `get_bone_global_pose` gave the pose before the physics, so checks of a fall looked at somebody standing. Take the pose in the signal `skeleton_updated`.
- **An addon has a convention for bones.** One took each bone's Y for the way of the limb. With bones that rest unturned the arms reached the wrong way in a fall, and it looked nearly right. Test with both kinds.
- **Measure what is drawn, not what is reckoned.** Nobody's limbs jumped, said the test, and it was right about the physics. On the screen people flashed up metres away for one frame each time they got up.
- **Test the second time.** The first fall was fine. After one get-up a clock that was never set back kept people on their feet for ever. Do everything twice, break it off in the middle, and do it beside a wall, on a slope and at a ledge.
- **Look for a place, do not push into one.** Moving a body until it no longer touches put people under the ground beside a bench and on top of tables. Test a handful of places for room and take the nearest, or wait.
- **People need a moment.** Feet that step the instant somebody is shoved look like a machine. A fifth of a second made it human.
- **Search a motion library by what goes wrong in life.** Falls, limps and get-ups were in the free recordings all along, under words nobody had looked for.
- **A width is a source too.** A highway got the width that a browser game had guessed, and kept it through two engines: 12.6 m instead of 25. Nobody asked, for each part of it looked right. Lay one photograph over the plan of
  anything that was taken over from earlier work, before more is built beside it.
- **A switch that says off may not be all of it.** A stream ran at half speed for a day with the engine's drawing loop switched off. Reading a picture back leaves work behind, and the engine draws everything to get it done. Timing
  the parts found nothing. A stack sample of the running game, `sample PID 5` on a Mac, showed the same call at two places in ten seconds.
- **A guess that suits one place is a mistake in the next.** Two to four storeys are right for a street in a town. Along a road through a wood it put blocks of flats beside the lodges, and nobody noticed, since the number was in no
  list of the place. Look at the tallest things of every new piece from the road, and ask of each number that nobody measured where it came from.
- **A thing that is stretched is stretched in all its parts.** A tree of twice its height has leaves of twice their length. When something looks like a toy, look at the size of its smallest part first.
- **Let the surest sign lead, not correct.** A road was first looked for by its asphalt and then moved under its yellow line. In the shade of trees the first search went 9 m into the verge, and the line was out of reach
  for the second. But first ask whose sign it is: beside a second road the only yellow line drew both roads onto itself. Ask the sharpest measure first and let the others fill in between. And measure the result again on the picture it came from: how far the finished road lies from the line that is still seen.
- **What stands for a thing from afar has to be made of the same things.** A tree in one picture let the sun through its trunk as through its leaves. One in ten kinds showed it: the first with a long bare trunk.
- **Beside each other only if all fit.** Three steps of a build at once wanted 12 GB on a computer with 8. Each needed a quarter of a minute alone, and together they had done nothing after four. Look at the memory of one
  before starting three, and let a picture stay in bytes until it is worked on.
- **Asking again helps only if the wrong answer is forgotten.** A photograph that broke off was read again four times, each time out of the library's own memory. Test a repair of the network with a server that really breaks off.
- **Look at a thing while it happens, not only at how it ends.** A test asked whether a saved game had built the right place, and it had, after building two others first. Write down what is done in what order, and ask about that.
- **Read what a tool counts, and drive over what it built.** A town reported one road on another level, among ten other numbers. It was the bridge of the main road, and both lanes turned round before it. A tool should name what it leaves out, not
  count it, and a new stretch is looked at from the wheel, with every bridge from its side, before anything else is done with it.
- **Two that meet are measured alike.** A better way to find a road went into the newest stretch alone, and it met its neighbour, traced the old way, with a kink of 1.8 m. Mended there, the next line had one of 2.2. When a measure gets better, whatever touches
  the new piece is measured again, and one test goes over every line that there is, not only over the new one.
- **Look up what happened to the very thing.** A windscreen was about to crack in every crash, as in films. The report on the same car after the same crash says: windscreen, none; windows, none. It took ten minutes to find
  and gave the depth at six places, the way of the wheels and photographs from all sides as well.
- **A fault that everything sees means the test is broken.** 59 of 58 faults were seen, because the copy without a fault failed too. Run that one first, and count it apart.
- **A fix gets the same look as what it mends.** The second look at a review's fixes found a new hole in one: a fast car went straight through a wall that it met off its middle. The shallowest side of an overlap is the side it
  came through only as long as it moves slowly. Try each new rule for contact at 8 and at 40 m/s, in the middle and at the edge.
- **A sign means nothing where it was never tried.** To the infrared, green is what lives. In deep shadow bare rock is as green, since only the blue sky shines there. Before a rule decides over a million points, look at what it says of the ones it is for.
- **Break the neighbour's wall too, in the test.** Houses fell, holes opened, and every test town had its houses standing alone. In a town with houses wall to wall the neighbour lost its side, a second hole at a corner shut the first, and on a hill no car got through at all. Whoever writes
  the test builds the town that the code was thought out for. Let somebody else build the next one.
- **Read what the map already says before inventing.** Three circles in an outline were three tanks, and `surface=concrete` stood on the bridges from the first day. Both were thrown away, and what was drawn in their place had been guessed. For each new kind
  of thing list all that its source says of it, and what of that nobody uses yet.
- **Let a thing end where it was seen to end.** Water left an edge as fast as a plain formula said, and landed a metre and a half beside the foot that a survey had, since the edge that is drawn is not quite the real one. What is known at both ends
  is solved for what lies between. An invented cliff in a test showed it, and not the picture, which looked right.
- **After new data, import before looking.** A forest floor still lay on a beach although the file was already free of it: the picture came out of the engine's store of the day before. One look at the numbers in the file shows which of the two is wrong.
- **Ask a test what it does not ask.** A curtain missed its foot by 80 centimetres in a test that passed: it looked at the height where the water lands and at the side, and never at how far. For each number that a tool is given, one line of the test holds it against what comes out.
- **Look at it from where nobody stands.** From the road the surf was fine for eight stretches of coast. From above it stood across the shore in even stripes, and a bridge that carried its road well enough stood on a dam. One look from the air for each new kind of thing, before the players find a way up there.
- **An optional tag that is missing says nothing.** A bridge without `layer` was still a bridge. Where a tool of others leans on a tag, give it what the rest of the entry already says, and test with an entry that has the least.
- **Two sources that differ tell which one is wrong.** The map had a bridge of 69 m and the inventory one of 80, and nobody compared them, so the road dived into the gorge at its end for three stretches. It showed when a second map of the same bridge gave it another height. Print both numbers where they meet, and look at the profile of a road and not only at the road.
- **What lies in pieces side by side is reckoned as one.** Nine maps each knew the right waves for themselves, and at every line between two a crest would have jumped by up to half a wave. A test that only asks whether both have a file does not see that. Hold the numbers of both sides against each other on the line itself, also where nobody owns the ground. Handing numbers on from one piece to the next looked like the cure and only moved the jump to where the test did not look: the first piece never learns from the second. Go round until nothing changes, and test that a thing cut up is the thing in one piece.
- **The builders drew it.** What a laser from the air cannot see below a deck stood in a public journal of 1939, with every span to the inch. Look for who built a thing and where they wrote of it before guessing from photographs, and lay the drawing over the survey: where both know a line, they check each other.
- **What is called a height is a difference.** A sheet of heights of plants had trees on a bare rock, because the ground it counted from was not ours. Ask of every such number from where it was measured, and hold it against the other half when that exists.
- **Try a new rule on the old places before it is one.** A rule that took 25,000 points of rock out of seven stretches took 360,000 out of three others, where the survey was of another year. The count alone gave it away. Print how much a cure changes, for every place that has it, and look at the one that is out of line.
- **A good library has a bad file.** Tracks shone like wet brick through eight stretches, and light, rain and colour were all looked at first. The scan's own roughness was nought in every pixel, as published. When a surface looks wrong, print the least, the mean and the greatest of each of its pictures before touching the light, and let the tool that fetches look once so that nobody else has to.
- **Ask every wall for its face.** A thing made of thousands of triangles can hide one that is missing or inside out for years. Stand in it, beside it, under it and above it, look all around, and ask of the first thing on each line of sight whether it turns its face to you. It costs half a minute
  without a screen. Ask the order of its corners and not the normals that shade it, which are rounded over edges: that mistake cost an hour and a cure for nothing. And break the maker once on purpose, to see that the question is a real one.
- **Some walls are not a surface.** Stones a metre long, each of another colour, are things, and no picture that repeats looks like them. Lay them one by one, and let the scan be only the skin of each.
- **A map can be younger than the ground.** A road that was moved after a landslide lies on the map where it is now, and in the survey where it was. Both are right, for their day. Ask of each source from when it is, look for the old road beside the new one, whose height is measured, and say what was
  moved since instead of bending the road to an old hill.
- **Everything ends somewhere, also the background.** One sheet of hills did for the first eight places and ended below the ninth, where fog, sea and near slopes hid the edge from every picture that was looked at. What is made once for a whole world needs a number for how far it goes, and a tool that adds the
  next before one gets there. A list kept by hand is the place where it will be forgotten.
- **Two points in one place are a question for everybody.** Which of them stays cannot be decided by one road looking at itself: the other road that joins there has to get the same answer. Whenever one thing is dropped for another, ask who else holds on to it.
- **A frame that fits one half.** A house was measured in squares along its walls, and where it bent the other half became a staircase. Nothing was wrong with the points, the outline or the numbers for how far it was off, which looked good. Count the parts: when a thing needs far more of them than a person
  would draw, it is looked at from the wrong side.
- **Take out what belonged to what you take out.** With the invented houses went their walls, but bushes from their balconies hung in the air, a fence stood before every shop, and palms lost their crowns or their trunks because one of the two reached into a new wall. Whatever goes, ask what stood on it, before it and half in it, and walk
  past all of it once.
