# Generated asset record

Mode: built-in `imagegen` (`gpt-image-2` path)

## Character master prompt

Create a front-facing traditional Bongo Cat desktop-pet master sprite using the second supplied image as the primary exact character reference and the first supplied image only for soft plush texture and cheerful charm. Preserve the brown penguin hood with round eyes and yellow beak, black bob and bangs, blue bow on viewer's left, gray eyes, blush, and black-and-white penguin suit. Seat the character behind a light warm-wood desktop with a centered compact dark keyboard; hide both arms completely for later animation layers. Render as a polished cute 3D plush figurine on a perfectly flat solid `#ff00ff` chroma-key background. No bowl, food, text, watermark, cast shadow, contact shadow, or reflection.

## Flipper master prompt

Render exactly one isolated black plush penguin flipper-shaped costume component matching the character master's fabric and lighting. Make it a soft tapered oval limb, gently bent, with a rounded lower tip, suitable for visually tapping a keyboard. Center it with generous padding on a perfectly flat uniform `#ff00ff` chroma-key background. No character, face, anatomy, body, desk, keyboard, food, text, logo, watermark, shadow, or reflection.

Both chroma-key outputs were converted locally to alpha PNGs. The final fixed-size engine layers were then produced by `tools/build_skin.py`.

## Live2D UV atlas repaint

The original `cat.2048/texture_00.png` was used as an immutable UV-layout edit target, with the supplied penguin-costumed character as design reference. The edit changed internal colors and details to black hair, a royal-blue bow, gray-black eyes, blush, black penguin sleeves, and a light wood desktop while retaining the original island arrangement. `tools/build_live2d_texture.py` then restored the original texture's alpha mask byte-for-byte before writing the runtime texture. This preserves compatibility with the unchanged `cat.moc3` mesh.
