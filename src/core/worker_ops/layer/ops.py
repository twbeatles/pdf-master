from __future__ import annotations

import logging
from typing import Any, cast

from ..._typing import WorkerHost
from ...worker_runtime.args import (
    _as_list,
    _as_str,
)

logger = logging.getLogger(__name__)


def _read_ocgs(doc: Any) -> list[dict[str, Any]]:
    """문서의 선택 콘텐츠 그룹(OCG) 목록. 구빌드에서는 빈 목록."""
    get_ocgs = getattr(doc, "get_ocgs", None)
    if not callable(get_ocgs):
        return []
    try:
        raw: Any = get_ocgs() or {}
    except Exception:
        return []
    layers: list[dict[str, Any]] = []
    for xref, info in dict(raw).items():
        try:
            xref_int = int(xref)
        except TypeError, ValueError:
            continue
        info_map = cast(dict[str, Any], info if isinstance(info, dict) else {})
        layers.append(
            {
                "xref": xref_int,
                "name": _as_str(info_map.get("name")),
                "on": bool(info_map.get("on", True)),
            }
        )
    layers.sort(key=lambda item: (str(item["name"]), int(item["xref"])))
    return layers


def _read_layer_config(doc: Any, all_xrefs: list[int]) -> tuple[list[int], list[int]]:
    """현재 보기 설정의 on/off xref 목록. 설정이 없으면 전체 표시 취급."""
    get_layer = getattr(doc, "get_layer", None)
    if not callable(get_layer):
        return list(all_xrefs), []
    try:
        config = get_layer() or {}
    except Exception:
        return list(all_xrefs), []
    if not isinstance(config, dict):
        return list(all_xrefs), []
    raw_on = config.get("on")
    raw_off = config.get("off")
    try:
        on_list = [int(x) for x in (raw_on if isinstance(raw_on, list) else all_xrefs)]
        off_list = [int(x) for x in (raw_off if isinstance(raw_off, list) else [])]
    except TypeError, ValueError:
        return list(all_xrefs), []
    return on_list, off_list


class WorkerLayerOpsMixin(WorkerHost):
    def list_layers(self):
        """PDF 레이어(OCG) 목록과 표시 여부 반환."""
        file_path = _as_str(self.kwargs.get("file_path"))

        doc = self._open_pdf_document(file_path)
        try:
            layers = _read_ocgs(doc)
            on_list, off_list = _read_layer_config(
                doc, [int(layer["xref"]) for layer in layers]
            )
            off_set = set(off_list)
            on_set = set(on_list)
            for layer in layers:
                xref = int(layer["xref"])
                layer["visible"] = xref in on_set and xref not in off_set
            self.kwargs["result_layers"] = layers
            self._set_result_payload(layers=layers)
            self._emit_progress_if_due(100)
            self.finished_signal.emit(self._get_msg("msg_layers_listed", len(layers)))
        finally:
            doc.close()

    def set_layers(self):
        """이름 기준 레이어 표시 켜기/끄기. 지정하지 않은 레이어는 유지."""
        file_path = _as_str(self.kwargs.get("file_path"))
        output_path = _as_str(self.kwargs.get("output_path"))
        on_names = [str(n) for n in _as_list(self.kwargs.get("on")) if str(n)]
        off_names = [str(n) for n in _as_list(self.kwargs.get("off")) if str(n)]
        if not on_names and not off_names:
            self.error_signal.emit(
                self._get_msg("err_required_parameter_missing", "on/off")
            )
            return

        doc = self._open_pdf_document(file_path)
        try:
            layers = _read_ocgs(doc)
            by_name = {
                str(layer["name"]): int(layer["xref"])
                for layer in layers
                if str(layer["name"])
            }
            unknown = [n for n in (*on_names, *off_names) if n not in by_name]
            if unknown:
                self.error_signal.emit(
                    self._get_msg(
                        "err_operation_failed",
                        f"unknown layer(s): {', '.join(unknown)}",
                    )
                )
                return
            set_layer = getattr(doc, "set_layer", None)
            if not callable(set_layer):
                self.error_signal.emit(
                    self._get_msg(
                        "err_operation_failed",
                        "set_layer is not available in this PyMuPDF build",
                    )
                )
                return
            on_list, off_list = _read_layer_config(doc, list(by_name.values()))
            on_set = (set(on_list) | {by_name[n] for n in on_names}) - {
                by_name[n] for n in off_names
            }
            off_set = (set(off_list) | {by_name[n] for n in off_names}) - {
                by_name[n] for n in on_names
            }
            try:
                set_layer(-1, on=sorted(on_set), off=sorted(off_set))
            except Exception as exc:
                self.error_signal.emit(self._get_msg("err_operation_failed", str(exc)))
                return
            self._check_cancelled()
            self._atomic_pdf_save(doc, output_path)
            self._emit_progress_if_due(100)
            self.finished_signal.emit(
                self._append_signature_warning(
                    self._get_msg("msg_layers_updated"), doc
                )
            )
        finally:
            doc.close()


__all__ = ["WorkerLayerOpsMixin"]
