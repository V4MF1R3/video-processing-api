from celery import Celery
import uuid
import os
import ffmpeg
import requests

# Celery configuration
celery_app = Celery("video_tasks", broker="redis://:1911@localhost:6379/0")

def trim_video(input_path, output_path, start, end):
    """
    Trim a video file between start and end times using ffmpeg.
    Returns the output file path.
    """
    (
        ffmpeg
        .input(input_path, ss=start, to=end)
        .output(output_path, c='copy')
        .overwrite_output()
        .run()
    )
    return output_path


def add_overlay(input_path, output_path, overlays=None):
    """
    Add overlays (image, video, text) to a video using ffmpeg.
    Supports config for position, scale, opacity, etc.
    Returns the output file path.
    """
    # Convert input_path to forward slashes
    input_path = input_path.replace("\\", "/")
    main = ffmpeg.input(input_path)
    video_stream = main.video
    audio_stream = main.audio

    # Use an environment variable for font path, fallback to Nirmala.ttc
    FONT_FILE_PATH = os.environ.get("FFMPEG_FONT_PATH", "Nirmala.ttc")

    # Chain overlays in the order: image, video, text
    # Find overlays by type
    image_overlay = next((o for o in overlays if o.get("type") == "image"), None)
    video_overlay = next((o for o in overlays if o.get("type") == "video"), None)
    text_overlay = next((o for o in overlays if o.get("type") == "text"), None)

    # 1. Overlay image
    if image_overlay:
        content = image_overlay.get("content")
        if content:
            content = content.replace("\\", "/")
        position = image_overlay.get("position", "W-w-10:10")
        start = image_overlay.get("start_time", 0)
        end = image_overlay.get("end_time", 9999)
        config = image_overlay.get("config", {})
        if not content or not os.path.exists(content):
            print(f"Warning: Image overlay file not found at path: {content}")
        else:
            try:
                x_pos, y_pos = position.split(":", 1)
            except (ValueError, AttributeError):
                x_pos, y_pos = "W-w-10", "10"
            overlay_input = ffmpeg.input(content)
            # Apply config: scale, opacity
            if config.get("width") or config.get("height"):
                scale_args = {}
                if config.get("width"):
                    scale_args['w'] = config["width"]
                if config.get("height"):
                    scale_args['h'] = config["height"]
                overlay_input = overlay_input.filter('scale', **scale_args)
            # Always use the output of colorchannelmixer as the input to overlay
            if config.get("opacity"):
                overlay_input = overlay_input.filter('format', 'rgba').filter('colorchannelmixer', aa=config["opacity"])
            video_stream = ffmpeg.overlay(
                video_stream,
                overlay_input,
                x=x_pos,
                y=y_pos,
                enable=f"between(t,{start},{end})"
            )

    # 2. Overlay video
    if video_overlay:
        content = video_overlay.get("content")
        position = video_overlay.get("position", "W-w-10:H-h-10")
        start = video_overlay.get("start_time", 0)
        end = video_overlay.get("end_time", 9999)
        config = video_overlay.get("config", {})
        if not content or not os.path.exists(content):
            print(f"Warning: Video overlay file not found at path: {content}")
        else:
            try:
                x_pos, y_pos = position.split(":", 1)
            except (ValueError, AttributeError):
                x_pos, y_pos = "W-w-10", "H-h-10"
            overlay_input = ffmpeg.input(content, stream_loop=-1)
            # Apply config: scale, opacity
            if config.get("width") or config.get("height"):
                scale_args = {}
                if config.get("width"):
                    scale_args['w'] = config["width"]
                if config.get("height"):
                    scale_args['h'] = config["height"]
                overlay_input = overlay_input.filter('scale', **scale_args)
            # Always use the output of colorchannelmixer as the input to overlay
            if config.get("opacity"):
                overlay_input = overlay_input.filter('format', 'rgba').filter('colorchannelmixer', aa=config["opacity"])
            delayed_overlay_video = overlay_input.setpts(f'PTS-STARTPTS+{start}/TB')
            video_stream = ffmpeg.overlay(
                video_stream,
                delayed_overlay_video,  # Use the time-shifted stream here
                x=x_pos,
                y=y_pos,
                eof_action="pass",
                enable=f"between(t,{start},{end})"
            )

    # 3. Draw text
    if text_overlay:
        content = text_overlay.get("content")
        position = text_overlay.get("position", "(W-w)/2:(H-h)/2")
        start = text_overlay.get("start_time", 0)
        end = text_overlay.get("end_time", 9999)
        font_size = text_overlay.get("font_size", 48)
        font_color = text_overlay.get("color", "white")
        opacity = text_overlay.get("opacity", 1.0)
        fontcolor_with_opacity = f"{font_color}@{opacity}"
        try:
            x_pos, y_pos = position.split(":", 1)
        except (ValueError, AttributeError):
            x_pos, y_pos = "(W-w)/2", "(H-h)/2"
        video_stream = video_stream.filter(
            "drawtext",
            text=content,
            fontfile=FONT_FILE_PATH,
            x=x_pos,
            y=y_pos,
            fontsize=font_size,
            fontcolor=fontcolor_with_opacity,
            enable=f"between(t,{start},{end})"
        )

    (
        ffmpeg.output(
            video_stream,
            audio_stream,
            output_path,
            vcodec="libx264",
            acodec="copy",
            pix_fmt="yuv420p"
        )
        .overwrite_output()
        .run(quiet=True)
    )
    return output_path


def transcode_video(input_path, output_dir, qualities):
    """
    Transcode a video to multiple qualities (1080p, 720p, 480p).
    Preserves aspect ratio and pads as needed.
    Returns a dict of quality to output file path.
    """
    outputs = {}
    for quality in qualities:
        if quality == "1080p":
            target_w, target_h = 1920, 1080
        elif quality == "720p":
            target_w, target_h = 1280, 720
        elif quality == "480p":
            target_w, target_h = 854, 480
        else:
            continue

        output_path = os.path.join(output_dir, f"{os.path.basename(input_path).split('.')[0]}_{quality}.mp4")
        output_path = output_path.replace("\\", "/")

        # Use scale to fit within target, then pad to exact size
        vf = f"scale='min({target_w}/iw\,{target_h}/ih)*iw':'min({target_w}/iw\,{target_h}/ih)*ih',pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2"
        (
            ffmpeg
            .input(input_path)
            .output(output_path, vf=vf)
            .overwrite_output()
            .run()
        )
        outputs[quality] = output_path
    return outputs


def extract_metadata(file_path):
    """
    Extract duration and size metadata from a video file using ffmpeg.
    Returns (duration, size).
    """
    print("Probing file:", file_path)
    probe = ffmpeg.probe(file_path)
    duration = float(probe['format']['duration'])
    size = int(probe['format']['size'])
    return duration, size


def send_callback(callback_url, payload):
    """
    Send a POST request to the callback URL with the given payload.
    """
    if callback_url:
        try:
            requests.post(callback_url, json=payload)
        except Exception as e:
            print(f"Callback failed: {e}")


# --- Celery Tasks ---
@celery_app.task
def process_metadata(file_path, callback_url=None, filename=None, job_id=None):
    """
    Celery task: Extract metadata from a video and send callback.
    """
    duration, size = extract_metadata(file_path)
    send_callback(callback_url, {
        "job_type": "metadata",
        "filename": filename,
        "duration": duration,
        "size": size,
        "job_id": job_id
    })
    return duration, size


@celery_app.task
def process_trim(input_path, output_path, start, end, callback_url=None, video_id=None, job_id=None):
    """
    Celery task: Trim a video and send callback with result path.
    """
    result_path = trim_video(input_path, output_path, start, end)
    send_callback(callback_url, {
        "job_type": "trim",
        "video_id": video_id,
        "output_path": result_path,
        "start_time": start,
        "end_time": end,
        "job_id": job_id
    })
    send_callback(callback_url, {
        "job_type": "trim",
        "video_id": video_id,
        "output_path": result_path,
        "start_time": start,
        "end_time": end
    })
    return result_path


@celery_app.task
def process_overlay(input_path, output_path, overlays, callback_url=None, video_id=None, delete_overlay_files=None, job_id=None):
    """
    Celery task: Add overlays to a video and send callback with result path.
    """
    # Pass all overlays to add_overlay for sequential processing
    add_overlay(input_path, output_path, overlays=overlays)

    # Send callback for the last overlay only
    if overlays:
        last_overlay = overlays[-1]
        callback_payload = {
            "job_type": "overlay",
            "video_id": video_id,
            "output_path": output_path,
            "overlay_type": last_overlay.get("type"),
            "content": last_overlay.get("content"),
            "position": last_overlay.get("position"),
            "start_time": last_overlay.get("start_time"),
            "end_time": last_overlay.get("end_time"),
            "language": last_overlay.get("language"),
            "config": last_overlay.get("config"),
            "job_id": job_id
        }
        send_callback(callback_url, callback_payload)

    # File deletion disabled as requested
    return output_path


def add_watermark(input_path, output_path, image_path, position, config=None):
    """
    Add a watermark image to a video using ffmpeg.
    Supports config for width, height, opacity, etc.
    Returns the output file path.
    """
    main = ffmpeg.input(input_path)
    # Default config
    opacity = 0.7
    width = None
    height = None
    if config:
        opacity = config.get("opacity", opacity)
        width = config.get("width")
        height = config.get("height")
    watermark_input = ffmpeg.input(image_path).filter('format', 'rgba').filter('colorchannelmixer', aa=opacity)
    if width or height:
        scale_args = {}
        if width:
            scale_args['w'] = width
        if height:
            scale_args['h'] = height
        watermark_input = watermark_input.filter('scale', **scale_args)
    try:
        x_pos, y_pos = position.split(':')
    except (ValueError, AttributeError):
        x_pos, y_pos = '10', '10'
    video = ffmpeg.overlay(
        main.video,
        watermark_input,
        x=x_pos,
        y=y_pos
    )
    ffmpeg.output(
        video,
        main.audio,
        output_path,
        vcodec='libx264',
        acodec='copy',
        pix_fmt='yuv420p'
    ).overwrite_output().run()
    return output_path

@celery_app.task
def process_watermark(input_path, output_path, image_path, position, callback_url=None, video_id=None, delete_watermark_file=None, job_id=None, config=None):
    """
    Celery task: Add watermark to a video and send callback with result path.
    """
    result_path = add_watermark(input_path, output_path, image_path, position, config)
    send_callback(callback_url, {
        "job_type": "watermark",
        "video_id": video_id,
        "output_path": result_path,
        "image_path": image_path,
        "position": position,
        "job_id": job_id
    })
    send_callback(callback_url, {
        "job_type": "watermark",
        "video_id": video_id,
        "output_path": result_path,
        "image_path": image_path,
        "position": position
    })
    # File deletion disabled as requested
    return result_path


@celery_app.task
def process_transcode(input_path, output_dir, qualities, callback_url=None, video_id=None, job_id=None):
    """
    Celery task: Transcode a video to multiple qualities and send callback with output paths.
    """
    outputs = transcode_video(input_path, output_dir, qualities)
    send_callback(callback_url, {
        "job_type": "transcode",
        "video_id": video_id,
        "outputs": outputs,
        "job_id": job_id
    })
    send_callback(callback_url, {
        "job_type": "transcode",
        "video_id": video_id,
        "outputs": outputs
    })
    return outputs
