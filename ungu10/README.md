# 10 Years of Ungu Capoeira School: highlights reel

24.5 s vertical reel (1080x1920, 30 fps) built from 20 photos of the 10-year event.
Cuts land on the berimbau beat (one photo every 2 beats).

The event photos, the berimbau track and the rendered videos are kept out of git
(they show people, including children). Put the selected photos in `ungu10/photos/`
as `<number>.jpg` and the track in `ungu10/audio/berimbau.wav`, then run:

    python3 ungu10/build.py --silent

Outputs: `out/ungu_10_years_reel.mp4`, `out/ungu_10_years_reel_no_music.mp4`, `out/cover.jpg`.

Structure: hook "10 YEARS IN AUSTRALIA" on the banner → THE RODA → THE NEXT GENERATION →
THE MUSIC → THE TRAINING → THE CELEBRATION → group photo "10 YEARS. ONE FAMILY." →
end card (Obrigado, first class free, @ungucapoeira.brunswick, Axé!). Edit `MONTAGE` in `build.py`.
