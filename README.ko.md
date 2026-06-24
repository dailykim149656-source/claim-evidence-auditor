# Claim Evidence Auditor

![Claim Evidence Auditor 로고](plugins/claim-evidence-auditor/assets/logo.svg)

[English README](README.md)

Claim Evidence Auditor는 비즈니스 문서 안의 근거가 약한 주장, 출처가 부족한 주장, 개인정보 위험이 있는 문장, 과도하게 확신하는 표현을 점검하는 오픈소스 Codex 플러그인입니다.

공개 가능한 플러그인 본체는 [`plugins/claim-evidence-auditor`](plugins/claim-evidence-auditor)에 있습니다. 이 작업 공간에는 실험, 테스트, 로컬 실행 산출물이 함께 있을 수 있으므로, `.gitignore`는 공개 저장소에 포함하면 안 되는 파일을 제외하도록 구성되어 있습니다.

## 왜 만들었나요

이 프로젝트는 문서 작성에서 자주 생기는 문제에서 시작했습니다. 초안에는 “그럴듯하지만 아직 근거가 부족한 문장”이 쉽게 들어갑니다. AI로 초안을 만들면 이 문제는 더 커집니다. 모델은 매끄러운 문장을 빠르게 만들지만, 그 문장이 실제로 공개 출처로 뒷받침되는지는 별도의 검토가 필요합니다.

Claim Evidence Auditor는 이 검토 과정을 반복 가능한 워크플로우로 만듭니다. 문서에서 근거 확인이 필요한 주장을 뽑고, 공개 출처 메타데이터와 비교한 뒤, 주장별 상태와 더 안전한 대체 문장을 만들어 줍니다.

## 빠른 시작

```powershell
cd plugins\claim-evidence-auditor
python claim_auditor\reference_core.py evidence `
  --profile profiles\generic-business.json `
  --inputs examples\generic-business `
  --sources examples\generic-business\sample_sources.jsonl `
  --out work\generic
```

자세한 사용법은 [`plugins/claim-evidence-auditor/README.ko.md`](plugins/claim-evidence-auditor/README.ko.md)를 참고하세요.

## 공개 전 체크리스트

- `logs/`, `.codex/`, `.claude/`, `submissions/`, 로컬 `work/` 산출물을 Git에 넣지 않습니다.
- 공개 대상은 플러그인 루트와 필요한 문서/예제입니다.
- API 키, 고객 데이터, 비공개 문서, AI 대화 로그를 포함하지 않습니다.
- 릴리스 전에 `python -m pytest -q`를 실행합니다.
