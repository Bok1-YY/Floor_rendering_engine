"""Offline checks for cabinet rendering and per-model queue isolation."""
import asyncio
from pathlib import Path

import pytest
from fastapi import HTTPException
from PIL import Image

from Floor_engine_server import routes_jobs as jobs, server_state as state
from Floor_engine_server.cabinet_prompts import cabinet_prompt
from Floor_engine_server.config import GEMINI_MODEL_MAP
from Floor_engine_server.models import BANANA_NAMES, new_job, ensure_model_runs
from Floor_engine_server.server_helpers import panel_require_second_image
from Floor_engine_server.server_schemas import GenParams, JobSubmitRequest, FreeJobSubmitRequest


def test_modes_are_disjoint(swatch_image):
    request = JobSubmitRequest(image_path=swatch_image, params=GenParams(
        workflow_mode='橱柜模式', cabinet={'mode': '原图换饰面', 'door': 'Shaker 框门'}))
    with pytest.raises(HTTPException):
        panel_require_second_image(request)
    prompt = cabinet_prompt(request.params.cabinet)
    assert 'image 1' in prompt and 'Image 2' in prompt and 'Shaker' not in prompt
    request.room_path = request.ref_path = swatch_image
    request.params.cabinet = {'door': 'Shaker 框门', 'scope': '仅中岛'}
    panel_require_second_image(request)
    assert not request.room_path and not request.ref_path
    prompt = cabinet_prompt(request.params.cabinet)
    assert 'Shaker' in prompt and 'freestanding island' in prompt
    assert not jobs.supports_auto_color_match(request.params.workflow_mode)


@pytest.mark.parametrize("free", [False, True])
def test_six_models_and_retry(free, monkeypatch, swatch_image, tmp_path):
    calls = []
    def generate(key, model, prompt, swatch, size, ar, room, ref, stage, cancel, bevel, *rest):
        calls.append((model, size))
        if not free:
            assert 'slab fronts' in prompt and 'SPC' not in prompt
            assert '细长拉手' in prompt and 'Scandinavian' not in prompt
            assert not (room or ref or bevel)
        if model == 'gemini-nano-banana-3' and calls.count((model, size)) == 1:
            return None, 'offline failure', 'google'
        return Image.new('RGB', (20, 15)), None, 'google'

    def save(img, name, path):
        result = tmp_path / (name + '.jpg')
        img.save(result)
        return str(result)

    monkeypatch.setattr(jobs, 'call_image_generate', generate)
    monkeypatch.setattr(jobs, 'save_api_result_jpg', save)
    monkeypatch.setattr(jobs, 'record_usage', lambda *args: None)
    monkeypatch.setattr(jobs, 'api_write_to_record', lambda *args: None)
    monkeypatch.setattr(state.JOBS, 'persist', lambda: None)
    keys = list(BANANA_NAMES)
    job = new_job('test', '12:00', 'custom')
    job.model_targets = keys
    ensure_model_runs(job)
    sizes = {'b21': '2K'}
    if free:
        req = FreeJobSubmitRequest(prompt='test', image_paths=[swatch_image], resolution='8K',
                                   output_sizes=sizes, model_targets=keys)
    else:
        req = JobSubmitRequest(image_path=swatch_image, model_targets=keys,
                               params=GenParams(workflow_mode='橱柜模式', resolution='8K',
                                                cabinet={'style': '北欧自然', 'style_source': '识别',
                                                         'style_brief': '中古风，细长拉手'},
                                                output_sizes=sizes, seam_type='圆弧倒角'))
    async def run():
        state.init_runtime(1)
        await (jobs._run_free_job_bg if free else jobs._run_job_bg)(job, req)
        assert job.status == 'partial', job.error
        await jobs._retry_bg(job)
        assert job.status == 'done', job.error

    asyncio.run(run())
    assert len(calls) == 7
    assert calls[-1] == ('gemini-nano-banana-3', '8K')
    assert dict(calls) == {GEMINI_MODEL_MAP[BANANA_NAMES[k]]: size for k, size in
                           zip(keys, ['8K', '2K', '4K', '4K', '1K', '1K'])}
    assert all(Path(job.model_runs[k]['paths'][0]).exists() for k in keys)


def test_native_image_requests(monkeypatch, swatch_image):
    from Floor_engine_server import api
    requests = []

    class Stop:
        status_code = 400
        text = 'offline'

        def json(self):
            return {}

    def post(url, **kwargs):
        requests.append(kwargs['json'])
        return Stop()

    monkeypatch.setattr(api._req, 'post', post)
    monkeypatch.setattr(api, 'load_config', lambda: {})
    model = GEMINI_MODEL_MAP['Nano Banana 3']
    api.call_gemini_edit('offline', model, 'upscale', 'data', '8K', task='upscale')
    assert requests[-1]['generationConfig']['imageConfig'] == {'task': 'UPSCALE', 'imageSize': '8K'}
    assert len(requests[-1]['contents'][0]['parts']) == 1
    api.call_gemini_edit('offline', model, 'cabinet', 'data', task='cutout')
    assert requests[-1]['generationConfig']['imageConfig']['background'] == 'transparent'
    api.call_gemini_edit('offline', model, 'mask', 'data', mask_b64='mask')
    parts = requests[-1]['contents'][0]['parts'][1:]
    assert [p['imageMetadata']['referenceType'] for p in parts] == ['BASE_IMAGE', 'MASK']
    api.call_gemini_generate('offline', GEMINI_MODEL_MAP['Nano Banana'], 'test', swatch_image)
    assert 'imageSize' not in requests[-1]['generationConfig']['imageConfig']


def test_size_pricing(tmp_path, monkeypatch):
    from Floor_engine_server import usage_stats
    monkeypatch.setattr(usage_stats, '_USAGE_STATS_FILE', str(tmp_path / 'usage.json'))
    usage_stats.record_usage('橱柜模式', 'Nano Banana 2.1', 'google', True, resolution='2K')
    usage_stats.record_usage('橱柜模式', 'Nano Banana 3', 'google', True, resolution='8K')
    summary = usage_stats.load_usage_summary({'B2': 10, 'B2.1': 2, 'B3': 1, 'B3 · 8K': 3})
    assert summary['totals']['cost'] == 5
    assert summary['totals']['cost_complete']



def test_edit_can_add_a_new_pro_slot(swatch_image):
    from Floor_engine_server.models import add_model_candidate
    job = new_job('test', '12:00', 'custom')
    job.model_targets = ['b3']
    add_model_candidate(job, 'b3', swatch_image)
    add_model_candidate(job, 'pro', swatch_image)
    assert job.model_targets == ['b3', 'pro']
    assert job.pro_path == swatch_image


def test_legacy_suite_sizes():
    from Floor_engine_server.models import banana_size
    assert [banana_size(k, '8K') for k in BANANA_NAMES] == ['8K', '4K', '4K', '4K', '1K', '1K']
