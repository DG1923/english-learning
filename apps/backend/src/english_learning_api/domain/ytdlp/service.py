from __future__ import annotations

from dataclasses import dataclass

from english_learning_api.domain.transcript import Cue, Sentence, SubTrack
from english_learning_api.domain.ytdlp.helpers import _parse, _select
from english_learning_api.domain.ytdlp.ports import (
    CaptionFetcher,
    NoEnglishSubtitlesError,
    TranscriptProviderError,
)
from english_learning_api.shared.settings.ytdlp import SentenceLimits


@dataclass
class ServiceYtdlp:
    fetcher: CaptionFetcher
    limits: SentenceLimits | None = None

    def fetch_sentences(self, video_id: str) -> list[Sentence]:
        lim = self.limits or SentenceLimits()
        tracks = self.fetcher.list_subtitle_tracks(video_id)
        en_track = _select.select_en_track(tracks)
        if en_track is None:
            raise NoEnglishSubtitlesError(f"no English subtitles for video_id={video_id}")

        vi_track = _select.select_vi_track(tracks)
        en_json3: str | None = None
        vi_json3: str | None = None

        if vi_track is not None and vi_track.is_auto == en_track.is_auto:
            url_by_lang: dict[str, str] = {}
            if en_track.json3_url:
                url_by_lang[en_track.lang] = en_track.json3_url
            if vi_track.json3_url:
                url_by_lang[vi_track.lang] = vi_track.json3_url
            batch = self.fetcher.download_subtitle_json3_many(
                video_id,
                [en_track.lang, vi_track.lang],
                is_auto=en_track.is_auto,
                url_by_lang=url_by_lang,
            )
            en_json3 = batch.get(en_track.lang)
            vi_json3 = batch.get(vi_track.lang)

        en_sentences = self._sentences_from_en_track(
            video_id,
            en_track.lang,
            is_auto=en_track.is_auto,
            limits=lim,
            json3=en_json3,
            json3_url=en_track.json3_url,
        )
        if not en_sentences:
            raise NoEnglishSubtitlesError(
                f"empty English subtitles for video_id={video_id}"
            )

        if vi_track is None:
            return _parse.normalize_sentence_intervals(en_sentences)

        attached = self._attach_vi(
            en_sentences,
            video_id,
            vi_track,
            vi_json3=vi_json3,
        )
        return _parse.normalize_sentence_intervals(attached)

    def _sentences_from_en_json3(
        self, json3: str, *, limits: SentenceLimits
    ) -> list[Sentence]:
        words = _parse.parse_json3_words(json3)
        return _parse.group_words_to_sentences(words, limits=limits)

    def _sentences_from_en_track(
        self,
        video_id: str,
        lang: str,
        *,
        is_auto: bool,
        limits: SentenceLimits,
        json3: str | None = None,
        json3_url: str | None = None,
    ) -> list[Sentence]:
        content = json3 or self.fetcher.download_subtitle_json3(
            video_id, lang, is_auto=is_auto, json3_url=json3_url
        )
        if content:
            try:
                sentences = self._sentences_from_en_json3(content, limits=limits)
            except (ValueError, TypeError):
                sentences = []
            if sentences:
                return sentences

        en_vtt = self.fetcher.download_subtitle_vtt(
            video_id, lang, is_auto=is_auto
        )
        return _parse.split_long_sentences(
            _parse.merge_cues_to_sentences(_parse.parse_vtt(en_vtt), limits=limits),
            limits=limits,
        )

    def _vi_cues_from_json3(self, json3: str) -> list[Cue]:
        words = _parse.parse_json3_words(json3)
        return [Cue(start_ms=w.start_ms, end_ms=w.end_ms, text=w.text) for w in words]

    def _attach_vi(
        self,
        en_sentences: list[Sentence],
        video_id: str,
        vi_track: SubTrack,
        *,
        vi_json3: str | None = None,
    ) -> list[Sentence]:
        try:
            content = vi_json3 or self.fetcher.download_subtitle_json3(
                video_id,
                vi_track.lang,
                is_auto=vi_track.is_auto,
                json3_url=vi_track.json3_url,
            )
            if content:
                try:
                    cues = self._vi_cues_from_json3(content)
                except (ValueError, TypeError):
                    cues = []
                if cues:
                    return _parse.align_vi_to_en(en_sentences, cues)

            vi_vtt = self.fetcher.download_subtitle_vtt(
                video_id,
                vi_track.lang,
                is_auto=vi_track.is_auto,
            )
        except (NoEnglishSubtitlesError, TranscriptProviderError, RuntimeError):
            return en_sentences

        return _parse.align_vi_to_en(en_sentences, _parse.parse_vtt(vi_vtt))
