"""Offline tests of same-photo multi-finish generation."""
import asyncio

import pytest
from fastapi import HTTPException
from PIL import Image

from Floor_engine_server import routes_jobs, server_helpers, server_state
from Floor_engine_server.cabinet_prompts import cabinet_prompt
from Floor_engine_server.models import new_job, ensure_model_runs
from Floor_engine_server.server_schemas import GenParams, JobSubmitRequest


def request(source, swatch):
    return JobSubmitRequest(
        room_path=source, image_path=swatch, ref_path='stale-style.png', model_targets=['b3'],
        params=GenParams(workflow_mode='橱柜模式', aspect_ratio='4:3', cabinet={
            'mode': '原款家具换饰面', 'surface_notes': '只换桌面', 'grain': '横纹',
            'style_source': '识别', 'style_brief': 'ignored', 'notes': 'redesign',
            'layout': 'U 型', 'door': '平板门'}))


def test_no_new_design_and_no_missing_input(swatch_image):
    req = request(None, swatch_image)
    prompt = cabinet_prompt(req.params.cabinet)
    assert 'IMAGE 1' in prompt and 'IMAGE 2' in prompt and '只换桌面' in prompt
    assert 'horizontally' in prompt and 'hardware' in prompt and 'background' in prompt
    assert 'ignored' not in prompt and 'kitchen' not in prompt
    assert 'notes' not in req.params.cabinet and 'layout' not in req.params.cabinet
    with pytest.raises(HTTPException):
        server_helpers.panel_require_second_image(req)
    with pytest.raises(HTTPException):
        server_helpers.validate_furniture_source(request(swatch_image, swatch_image))


def test_same_original_multiple_finishes(tmp_path, monkeypatch):
    orig = tmp_path / 'room_table.png'
    Image.new('RGB', (60, 90), 'blue').save(orig)
    calls = []

    def generate(key, model, prompt, sample, size, ar, room, ref, stage, cancel, bevel, *args):
        with Image.open(sample) as im:
            calls.append((room, ar, ref, bevel, im.convert('RGB').getpixel((0, 0))))
        return Image.new('RGB', (60,90)), None, 'google'

    monkeypatch.setattr(routes_jobs, 'call_image_generate', generate)
    monkeypatch.setattr(routes_jobs, 'record_usage', lambda *args: None)
    monkeypatch.setattr(routes_jobs, 'api_write_to_record', lambda *args: None)
    monkeypatch.setattr(routes_jobs, 'save_api_result_jpg', lambda img, name, path: path)
    monkeypatch.setattr(server_state.JOBS, 'persist', lambda: None)

    async def run():
        server_state.init_runtime(1)
        for name in ['red', 'green']:
            sample = tmp_path / ('cabinet_' + name + '.png')
            Image.new('RGB', (40, 40), name).save(sample)
            req = request(str(orig), str(sample))
            server_helpers.panel_require_second_image(req)
            server_helpers.validate_furniture_source(req)
            job = new_job(name, 'now', 'custom')
            job.model_targets = req.model_targets
            ensure_model_runs(job)
            await routes_jobs._run_job_bg(job, req)
            assert job.status == 'done', job.error
            assert job.retry_ctx['rp'] == str(orig)
    asyncio.run(run())
    assert len(calls) == 2 and calls[0][-1] != calls[1][-1]
    assert all(call[:4] == (str(orig), '2:3', None, None) for call in calls)


def test_fal_all_models_keep_photo_first(tmp_path, swatch_image, monkeypatch):
    from Floor_engine_server import api, config
    from Floor_engine_server.models import BANANA_NAMES, banana_size
    original = tmp_path / 'room.png'
    Image.new('RGB', (24, 32), 'green').save(original)
    sent = []

    class Offline:
        status_code = 400
        text = 'offline'

        def json(self):
            return {}

    def capture(url, **kwargs):
        sent.append((url, kwargs['json']))
        return Offline()

    monkeypatch.setattr(api, 'load_config', lambda: {})
    monkeypatch.setattr(api._req, 'post', capture)
    for key, name in BANANA_NAMES.items():
        model = config.GEMINI_MODEL_MAP[name]
        size = banana_size(key, '8K')
        api.call_fal_generate('offline', model, 'edit', swatch_image, size, '3:4', str(original))
        url, body = sent[-1]
        assert url == 'https://fal.run/' + config.FAL_MODEL_MAP[model]
        assert body['image_urls'] == [api._file_to_data_uri(str(original)), api._file_to_data_uri(swatch_image)]
        assert body.get('resolution') == (None if key in ('b1', 'lite') else size)
    assert len({url for url, _ in sent}) == 6
