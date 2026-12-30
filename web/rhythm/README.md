# HipPy Rhythm 30

Run `sh rhythm/build.sh` in web after building pulse. It reuses the compressed FEM frames, two original sound assets and the hand surface from swing.py. Serve web/public over HTTP and use /rhythm/. Run `python rhythm/test.py` against localhost:3000 with Playwright and Chromium for the two-touch scoring test.

The white rings identify the contact patches available in the recorded FEM data. Each swipe starts on its own hand and scores on entering the matching patch. The two sides share a beat clock but have independent hit slots. Errors within min(170 ms, 40% of the beat) score 75. A central hit within 54% of that window scores 120. The pace bonus uses a tolerance of 0.35 Hz around a ramp from 1 to 4 Hz during seconds 3–27. The score measures timing, not tissue safety or physical accuracy. Simultaneous displacement is superposed and capped at 38 mm for display.
