# Claim Evidence Auditor

![Claim Evidence Auditor 로고](assets/logo.svg)

[English README](README.md)

Claim Evidence Auditor는 문서를 공개하거나 공유하기 전에 주장과 근거를 점검하는 오픈소스 Codex 플러그인입니다. 근거가 약한 주장, 출처가 부족한 주장, 개인정보 위험이 있는 문장, 과도하게 확신하는 표현을 찾고, 공개 출처 메타데이터와 비교한 뒤 더 안전한 문장으로 낮춰 쓰는 제안을 만듭니다.

CLI는 사용자가 지정한 `--out` 디렉터리에만 산출물을 씁니다. 로컬 로그, 생성 산출물, 비공개 데이터, API 키, 비밀번호, 토큰은 저장소에 포함하지 마세요.

## 시작 계기

이 프로젝트는 단순하지만 자주 반복되는 문서 품질 문제에서 출발했습니다. 초안에는 “좋아 보이지만 아직 근거가 준비되지 않은 주장”이 쉽게 들어갑니다. AI가 초안을 도와주면 문장은 더 빠르게 만들어지지만, 그 문장이 실제로 공개 자료로 검증 가능한지는 여전히 사람이 확인해야 합니다.

Claim Evidence Auditor는 그 확인 과정을 자동화 가능한 절차로 바꿉니다.

- 근거 확인이 필요한 문장을 추출합니다.
- 공개 출처 메타데이터와 비교합니다.
- 근거가 부족하거나 표현이 과한 문장을 표시합니다.
- 개인정보 패턴을 탐지합니다.
- source ledger와 rewrite suggestion을 생성합니다.

이 도구의 목적은 사람의 판단을 대체하는 것이 아닙니다. 문서를 배포하기 전에 약한 근거를 더 일찍 발견하고, 출처를 추가하거나 문장을 낮춰 쓸 수 있게 돕는 것입니다.

## 생성되는 산출물

`evidence` 명령은 네 가지 검토 산출물을 만듭니다.

- `claim_ledger.json`: 주장별 판정 결과를 담은 JSON
- `source_ledger.md`: 출처 ID, URL, 도메인, 설명을 정리한 문서
- `annotated_document.md`: 주장별 주석 문서
- `rewrite_suggestions.md`: 위험한 주장에 대한 더 안전한 대체 문장

주장 상태값:

- `SUPPORTED`: 두 개 이상의 공개 출처가 주장과 겹침
- `WEAK`: 한 개의 공개 출처만 주장과 겹침
- `REFERENCE_NEEDED`: 충분히 맞는 공개 출처가 없음
- `REWRITE_TO_HEDGE`: 표현이 근거보다 과하게 단정적임
- `PRIVATE_OR_PII_RISK`: 개인정보 패턴이 포함됨

## 로컬 Codex 플러그인으로 설치하기

플러그인이 `plugins/claim-evidence-auditor` 아래에 있는 저장소 루트에서 실행합니다.

```powershell
codex plugin marketplace add <repo-root>
codex plugin add claim-evidence-auditor@<marketplace-name>
```

예를 들어 repo-local marketplace 이름이 `claim-tools`라면:

```powershell
codex plugin marketplace add <repo-root>
codex plugin add claim-evidence-auditor@claim-tools
```

설치 후에는 새 Codex thread를 시작해야 플러그인 스킬이 확실히 로드됩니다.

## CLI 빠른 시작

이 플러그인 루트에서 실행합니다.

```powershell
python claim_auditor/reference_core.py evidence `
  --profile profiles/generic-business.json `
  --inputs examples/generic-business `
  --sources examples/generic-business/sample_sources.jsonl `
  --out work/generic
```

명령은 샘플 문서와 공개 출처 JSONL 파일을 읽고, `work/generic`에 검토 산출물을 생성합니다.

## 전체 CLI 워크플로우

```powershell
python claim_auditor/reference_core.py plan --profile profiles/generic-business.json --out work/generic
python claim_auditor/reference_core.py fetch --profile profiles/generic-business.json --out work/generic
python claim_auditor/reference_core.py ledger --profile profiles/generic-business.json --sources examples/generic-business/sample_sources.jsonl --out work/generic
python claim_auditor/reference_core.py audit --profile profiles/generic-business.json --inputs examples/generic-business --out work/generic
python claim_auditor/reference_core.py evidence --profile profiles/generic-business.json --inputs examples/generic-business --sources examples/generic-business/sample_sources.jsonl --out work/generic
```

명령별 역할:

- `plan`: 프로필을 바탕으로 공개 출처 조사 계획을 만듭니다.
- `fetch`: seed URL의 메타데이터를 가져옵니다.
- `ledger`: 프로필의 claim template을 출처 도메인과 비교합니다.
- `audit`: 입력 파일의 키워드와 개인정보 패턴을 요약합니다.
- `evidence`: claim ledger, source ledger, 문서 주석, rewrite suggestion을 생성합니다.

## Source JSONL 형식

각 줄은 하나의 공개 출처 record입니다.

```json
{"url":"https://www.nist.gov/itl/ai-risk-management-framework","domain":"nist.gov","ok":true,"title":"AI Risk Management Framework","description":"Public guidance for AI risk management."}
```

권장 필드:

- `url`: 공개 URL
- `domain`: 출처 도메인
- `ok`: 공개적으로 접근 가능하고 사용할 수 있으면 `true`
- `title`: 짧은 제목
- `description`: 주장 매칭에 사용할 출처 요약

## 프로필

기본 제공 프로필은 특정 회사가 아니라 기능/문서 유형 기준입니다.

- `generic-business.json`: 일반 비즈니스 문서
- `support-automation.json`: AI 지원 자동화, escalation, 개인정보 마스킹
- `travel-planning.json`: 여행 계획, 가용성 제약, 환각 위험, 콘텐츠 QA
- `risk-controls.json`: 내부통제, AI/cyber risk, evidence request, 검토 준비도

프로필은 일반 JSON 파일입니다. 문서 유형마다 출처 경계, claim template, keyword set이 다르면 새 프로필을 추가하면 됩니다.

## 개인정보와 공개 배포 주의사항

- 공개적으로 검증 가능한 출처를 사용합니다.
- 데모에는 synthetic example을 사용합니다.
- 별도의 데이터 거버넌스 절차가 없다면 고객 데이터나 비밀정보를 처리하지 않습니다.
- `logs/`, 생성된 `work/`, `.codex/`, `.claude/`, `.pytest_cache/`, `__pycache__/`, `.pyc` 파일을 commit하지 않습니다.
- 생성된 rewrite suggestion은 공개 전에 사람이 다시 검토합니다.

## 개발 검증

```powershell
python -m pytest -q
python -m compileall -q plugins/claim-evidence-auditor/claim_auditor tests
python C:\Users\daily\.codex\skills\.system\plugin-creator\scripts\validate_plugin.py plugins\claim-evidence-auditor
```

테스트는 CLI 동작, 패키징 위생, 공개 플러그인 표면에 회사 특화 이름이나 로컬 로그 산출물이 포함되지 않는지를 확인합니다.
