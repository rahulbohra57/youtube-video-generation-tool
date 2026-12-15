"""The web page polls the job record, so the pipeline must report progress and the result there."""
from unittest.mock import patch

SCENES = [{"scene": i, "narration": f"line {i}", "visual": f"picture {i}"} for i in (1, 2)]


def _run(**overrides):
    from app.routes import generate
    updates = []
    defaults = dict(
        ensure_dir=None, cleanup_files_older_than=None, generate_script="[]", extract_json=SCENES,
        apply_quality_controls=SCENES, review_package={"scenes": SCENES}, classify_music_genre="Happy",
        generate_audio=None, generate_image="tmp/scene.png", create_video=None,
        gcs_upload_video="https://storage.example/videos/final.mp4",
    )
    patches = [patch.object(generate, name, return_value=value) for name, value in defaults.items()]
    patches += [
        patch.object(generate.time, "sleep"),
        patch.object(generate.firestore_service, "create_or_update_job", side_effect=lambda _id, data: updates.append(data)),
        patch.object(generate.firestore_service, "mark_scene_checkpoint"),
        patch.object(generate.firestore_service, "record_quota_event"),
        patch.object(generate.firestore_service, "release_video_lock"),
    ]
    for p in patches:
        p.start()
    try:
        generate._run_pipeline_background("job", "Black holes", "en", "9:16", "voice", "owner")
    finally:
        for p in patches:
            p.stop()
    return updates


def test_job_reports_each_stage_in_order():
    stages = [u["stage"] for u in _run() if "stage" in u]
    assert stages == ["scenes", "render"]


def test_job_reports_how_many_scenes_to_expect():
    assert next(u for u in _run() if u.get("stage") == "scenes")["total_scenes"] == 2


def test_finished_job_has_what_the_page_needs():
    final = {}
    for update in _run():
        final.update(update)
    assert final["status"] == "completed"
    assert final["num_scenes"] == 2
    assert final["scenes"] == [{"visual": "picture 1", "narration": "line 1"}, {"visual": "picture 2", "narration": "line 2"}]
    assert final["video_url"] == "https://storage.example/videos/final.mp4"
