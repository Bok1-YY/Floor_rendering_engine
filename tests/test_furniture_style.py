"""Offline regressions for the cabinet/furniture workspace."""
import asyncio
from pathlib import Path

import pytest
from fastapi import HTTPException

from Floor_engine_server import api, records, routes_jobs, routes_library, server_helpers
from Floor_engine_server.cabinet_prompts import cabinet_prompt, FURNITURE_KINDS, FURNITURE_STYLES
from Floor_engine_server.models import new_job
from Floor_engine_server.server_schemas import FurnitureStyleRequest, GenParams


def test_furniture_analysis_is_separate_from_room_cache(monkeypatch, swatch_image):
    calls = []
    cache = {}
    monkeypatch.setattr(api, '_style_cache_get', cache.get)
    monkeypatch.setattr(api, '_style_cache_put', cache.__setitem__)
    monkeypatch.setattr(api, 'get_text_models', lambda: ['offline'])
    monkeypatch.setattr(api, 'load_config', lambda: {})

    class Response:
        status_code = 200

        def json(self):
            return {'candidates': [{'content': {'parts': [
                {'thought': True, 'text': 'ignore'},
                {'text': '中古风，黄铜圆钮' if len(calls) > 1 else 'room'},
            ]}}]}

    def post(url, **kwargs):
        calls.append(kwargs['json']['contents'][0]['parts'])
        return Response()

    monkeypatch.setattr(api._req, 'post', post)
    assert api.analyze_style_image('offline', swatch_image)[0] == 'room'
    for _ in range(2):
        assert api.analyze_style_image('offline', swatch_image, furniture=True) == ('中古风，黄铜圆钮', None)
    assert len(calls) == 2 and '单件家具' in calls[1][0]['text']
    assert calls[1][1]['inlineData']['mimeType'] == 'image/png'


def test_analysis_endpoint_validates_photo_and_hides_errors(monkeypatch, swatch_image):
    monkeypatch.setattr(server_helpers, 'UPLOAD_DIR', str(Path(swatch_image).parent))
    req = FurnitureStyleRequest(image_path=swatch_image)
    monkeypatch.setattr(routes_library, 'load_config', lambda: {})
    with pytest.raises(HTTPException) as exc:
        routes_library.analyze_furniture(req)
    assert exc.value.status_code == 400
    monkeypatch.setattr(routes_library, 'load_config', lambda: {'gemini_api_key': 'offline'})
    monkeypatch.setattr(routes_library, 'analyze_style_image', lambda *a, **kw: ('', 'upstream detail'))
    with pytest.raises(HTTPException) as exc:
        routes_library.analyze_furniture(req)
    assert exc.value.status_code == 502 and 'upstream detail' not in exc.value.detail
    monkeypatch.setattr(routes_library, 'analyze_style_image', lambda *a, **kw: ('现代极简', None))
    assert routes_library.analyze_furniture(req) == {'brief': '现代极简'}


def test_precise_style_and_legacy_floor_fields():
    params = GenParams(workflow_mode='橱柜模式', film_path='missing', floor_tone='old',
                       seam_type='圆弧倒角', cinematic_enabled=True, custom_addition='old',
                       cabinet={'mode': '单件家具', 'kind': '书桌', 'style': '北欧自然',
                                'style_source': '识别', 'style_brief': '圆角，黄铜拉手'})
    assert not params.film_path and not params.cinematic_enabled and not params.floor_tone
    prompt = cabinet_prompt(params.cabinet)
    assert 'writing desk' in prompt and '圆角，黄铜拉手' in prompt and 'Scandinavian' not in prompt
    assert 'kitchen' not in prompt and 'cabinet depth' not in prompt
    params.cabinet['style_source'] = '预设'
    preset = cabinet_prompt(params.cabinet)
    assert 'Scandinavian' in preset and '圆角，黄铜拉手' not in preset
    for name, instruction in FURNITURE_STYLES.items():
        assert instruction in cabinet_prompt({'style': name})
    for name, kind in FURNITURE_KINDS.items():
        assert kind in cabinet_prompt({'mode': '单件家具', 'kind': name})
    edit = cabinet_prompt({'mode': '原图换饰面', 'style': '意式现代'})
    assert 'Do not restyle' in edit and 'Lock the framing' in edit


def test_swatches_are_separated(tmp_path, monkeypatch):
    monkeypatch.setattr(records, 'UPLOAD_DIR', str(tmp_path))
    for filename in ['oak.png', 'cabinet_walnut.png', 'ref_desk.png', 'room_scene.png']:
        (tmp_path / filename).touch()
    assert records.list_recent_floor_swatches() == [str(tmp_path / 'oak.png')]
    assert records.list_recent_floor_swatches(cabinet=True) == [str(tmp_path / 'cabinet_walnut.png')]


def test_queue_actions_do_not_affect_hidden_jobs(monkeypatch):
    from Floor_engine_server.task_registry import TaskRegistry
    queue = TaskRegistry('offline', max_entries=8, is_terminal=lambda j: j.status == 'done')
    monkeypatch.setattr(routes_jobs.state, 'JOBS', queue)
    cabinet, floor = new_job('cabinet','now'), new_job('floor','now')
    cabinet.workflow_mode, floor.workflow_mode = '橱柜模式', '纯效果图'
    for job in (cabinet, floor):
        queue.add(job.job_id, job)
    start = queue.generation
    assert routes_jobs.cancel_all(cabinet=True)['stopped'] == 1
    assert not queue.is_cancelled(floor.job_id, start)
    assert queue.is_cancelled(cabinet.job_id, start)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(routes_jobs.polish_job(cabinet.job_id))
    assert exc.value.status_code == 400
    cabinet.status = floor.status = 'done'
    assert routes_jobs.clear_completed(cabinet=True)['cleared'] == 1
    assert queue.get(floor.job_id) is floor
