#!/bin/bash
# Encode one matted loop (RGBA PNG frames) into the delivery formats.
#   encode.sh <frames_dir> <name> <out_dir>
set -e
src=$1; name=$2; out=$3
mkdir -p "$out/webm" "$out/webp" "$out/mp4" "$out/png"
in=(-v error -y -framerate 24 -i "$src/%04d.png")

# transparent WebM (VP9 + alpha) — web, Figma, video editors
ffmpeg "${in[@]}" -c:v libvpx-vp9 -pix_fmt yuva420p -b:v 0 -crf 22 -g 120 -auto-alt-ref 0 -row-mt 1 \
  -metadata:s:v:0 alpha_mode=1 -an "$out/webm/$name.webm"

# transparent animated WebP, endless loop
ffmpeg "${in[@]}" -c:v libwebp_anim -lossless 0 -q:v 86 -compression_level 4 -loop 0 -an "$out/webp/$name.webp"

# opaque MP4 on white — PowerPoint and Keynote play this everywhere
ffmpeg "${in[@]}" -filter_complex "color=white:s=1080x1080:r=24[bg];[bg][0:v]overlay=shortest=1,format=yuv420p" \
  -c:v libx264 -crf 15 -preset slow -movflags +faststart -an "$out/mp4/${name}_white.mp4"

# transparent still (first frame)
cp "$src/0000.png" "$out/png/$name.png"
