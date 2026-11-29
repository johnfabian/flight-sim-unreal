"""Make the Mallory Square or Old Town comparison from two packaged-game capture runs.

Run 'python Scripts/waterfront_media.py --help' for the default locations.
Requires Pillow 10.1 or newer, ffmpeg with libx264, and ffprobe.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
PUBLISHED = ROOT / 'docs/screenshots'
WIDTH, HEIGHT = 1280, 720
HEADER = 56
FPS = 15
FRAMES = 450
VIEWS = [
    ('block', 'Custom House block'),
    ('arcade', 'Museum arcade'),
    ('streets', 'Streets and courtyard'),
    ('harbour', 'Approach from the Gulf'),
    ('fishing-boat', 'Fishing boat off Mallory Square'),
]
OLD_TOWN_VIEWS = [('whitehead','Whitehead to Fitzpatrick'),('duval','Fitzpatrick to Duval'),
                  ('shopfront','Across Greene Street'),('water','Key West harbour water'),
                  ('pilot','Through the cockpit glass'),('marina','Entering sheltered water')]


def arguments():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--old-town', action='store_true', help='Compare the two Old Town blocks against the previous waterfront')
    p.add_argument('--saved', type=Path,
                   help='Packaged Aeronaut/Saved folder containing FlypastFrames and ShowcaseCaptures')
    for side, label in [('before', 'HarbourReference'), ('after', 'KeyWestWaterfront')]:
        p.add_argument(f'--{side}-frames', type=Path, help=f'Override Saved/FlypastFrames/{label}')
        p.add_argument(f'--{side}-views', type=Path, help=f'Override Saved/ShowcaseCaptures/{label}')
    p.add_argument('--output', type=Path, default=PUBLISHED, help='Output folder (default docs/screenshots)')
    return p.parse_args()


def check_png(path):
    # Check every header before starting a long encode. FFmpeg decodes frame
    # payloads with -xerror; Pillow decodes the native-resolution stills.
    with path.open('rb') as stream:
        header = stream.read(24)
    if (header[:16] != b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'
            or len(header) != 24 or struct.unpack('>II', header[16:]) != (WIDTH, HEIGHT)):
        raise ValueError(f'Expected a native {WIDTH}x{HEIGHT} PNG at {path}')


def check_frames(folder):
    names = {f'frame-{i:04d}.png' for i in range(FRAMES)}
    actual = {p.name for p in folder.glob('frame-*.png')}
    if actual != names:
        missing, extra = sorted(names - actual), sorted(actual - names)
        raise ValueError(f'{folder}: expected 450 consecutive frames. '
                         f'Missing {len(missing)} {missing[:3]}; extra {len(extra)} {extra[:3]}')
    for name in sorted(names):
        check_png(folder / name)


def heading(title,labels):
    width = WIDTH * 2
    band = Image.new('RGB', (width, HEADER), (21, 28, 34))
    draw = ImageDraw.Draw(band)
    font = ImageFont.load_default(size=27)
    for x, text in [(22,labels[0]), (WIDTH + 22,labels[1])]:
        draw.text((x, HEADER / 2), text, fill='white', font=font, anchor='lm')
    draw.text((width - 22, HEADER / 2), title, fill=(201, 218, 224),
              font=ImageFont.load_default(size=21), anchor='rm')
    draw.line((WIDTH, 9, WIDTH, HEADER - 9), fill=(74, 89, 98), width=2)
    return band


def run_encoder(ffmpeg, arguments, destination):
    subprocess.run([ffmpeg, '-hide_banner', '-loglevel', 'error', '-nostdin', '-xerror',
                    '-y', '-filter_complex_threads', '2', *arguments,
                    '-frames:v', str(FRAMES), '-an', '-c:v', 'libx264', '-threads:v', '3',
                    '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                    '-movflags', '+faststart', str(destination)], check=True)


def frame_input(folder):
    return ['-threads', '2', '-framerate', str(FPS), '-start_number', '0',
            '-start_number_range', '1', '-i', str(folder / 'frame-%04d.png')]


def check_video(ffprobe, path, size):
    output = subprocess.check_output(
        [ffprobe, '-v', 'error', '-select_streams', 'v:0', '-show_entries',
         'stream=width,height,codec_name,nb_frames,r_frame_rate,duration', '-of', 'json', str(path)])
    stream, = json.loads(output)['streams']
    if ((stream['width'], stream['height']) != size or stream['codec_name'] != 'h264'
            or int(stream['nb_frames']) != FRAMES or stream['r_frame_rate'] != f'{FPS}/1'
            or abs(float(stream['duration']) - FRAMES / FPS) > .001):
        raise ValueError(f'Incorrect output stream for {path.name}: {stream}')


def render(before_frames, after_frames, before_views, after_views, output,old_town=False):
    views = OLD_TOWN_VIEWS if old_town else VIEWS
    prefix = 'old-town' if old_town else 'waterfront'
    labels = ('Previous waterfront','Old Town and harbour') if old_town else ('Previous harbour','Updated waterfront')
    title = 'Inland from Mallory Square' if old_town else 'The Custom House approach'
    ffmpeg = shutil.which('ffmpeg')
    ffprobe = shutil.which('ffprobe')
    if not ffmpeg or not ffprobe:
        raise ValueError('ffmpeg and ffprobe must be on PATH')
    if output.resolve() == PUBLISHED.resolve():
        if before_frames.resolve() == after_frames.resolve() or before_views.resolve() == after_views.resolve():
            raise ValueError('The published comparison requires separate previous and updated captures')
    for folder in [before_frames, after_frames]:
        check_frames(folder)
    for folder in [before_views, after_views]:
        for i in range(1, len(views) + 1):
            check_png(folder / f'view-{i}.png')
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output, prefix='.waterfront-film-') as temporary:
        temp = Path(temporary)
        deliverables = []
        for i, (key, view_title) in enumerate(views, start=1):
            pair = Image.new('RGB', (WIDTH * 2, HEIGHT + HEADER))
            pair.paste(heading(view_title,labels))
            for x, folder in [(0, before_views), (WIDTH, after_views)]:
                with Image.open(folder / f'view-{i}.png') as view:
                    pair.paste(view.convert('RGB'), (x, HEADER))
            dest = temp / f'{prefix}-{key}-comparison.jpg'
            pair.save(dest, quality=94, subsampling=0, optimize=True)
            deliverables.append(dest)

        cockpit = temp / f'{prefix}-cockpit.mp4'
        run_encoder(ffmpeg, frame_input(after_frames), cockpit)
        check_video(ffprobe, cockpit, (WIDTH, HEIGHT))
        deliverables.append(cockpit)

        header = temp / 'captions.png'
        heading(title,labels).save(header)
        comparison = temp / f'{prefix}-comparison.mp4'
        run_encoder(ffmpeg, [*frame_input(before_frames), *frame_input(after_frames),
                             '-threads', '1', '-loop', '1', '-framerate', str(FPS), '-i', str(header),
                             '-filter_complex',
                             '[0:v][1:v]hstack=inputs=2:shortest=1[views];'
                             '[2:v][views]vstack=inputs=2:shortest=1[film]', '-map', '[film]'], comparison)
        check_video(ffprobe, comparison, (WIDTH * 2, HEIGHT + HEADER))
        deliverables.append(comparison)
        # Previously published evidence stays usable if any source or encoding fails.
        for path in deliverables:
            os.replace(path, output / path.name)
            print(output / path.name)


if __name__ == '__main__':
    args = arguments()
    before,after = ('WaterfrontReference','KeyWestOldTown') if args.old_town else ('HarbourReference','KeyWestWaterfront')
    saved = args.saved or (ROOT/'Builds'/after/'Windows/Aeronaut/Saved')
    try:
        render(args.before_frames or saved/'FlypastFrames'/before,
               args.after_frames or saved/'FlypastFrames'/after,
               args.before_views or saved/'ShowcaseCaptures'/before,
               args.after_views or saved/'ShowcaseCaptures'/after,args.output,args.old_town)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
