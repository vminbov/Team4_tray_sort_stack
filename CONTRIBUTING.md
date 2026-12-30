# Vision 프로젝트 GitHub 협업 가이드

팀원 3명이 개발할 작업을 Issue로 등록·분담하고, 새로운 작업 단위로 브랜치를 생성한 뒤 개발 결과를 PR(Pull Request)로 공유·검토·통합하는 것을 기본 원칙으로 한다.

## 1. 브랜치 운영 구조

```text
feat/12-object-detection ──┐
feat/13-robot-control ─────┼── PR ──> dev ── PR ──> main
feat/14-stacking ──────────┘           통합          안정 버전
```

| 브랜치 | 역할 | 반영 기준 |
|---|---|---|
| `main` | 시연 가능한 안정 버전 | 통합 검증, 실제 시연 및 작업자 확인 완료 |
| `dev` | 기본 개발·통합 브랜치 | 작업 단위 PR, 다른 팀원 최소 1명 리뷰 |
| `type/issue-number-task-name` | 개별 작업 브랜치 | 최신 `dev`에서 분기, 하나의 주요 작업 수행 |

PR은 브랜치가 아니라 변경사항을 다른 브랜치에 병합하기 위한 요청이다. `main`과 `dev`에서는 직접 작업하거나 Push하지 않는다.

## 2. 프로젝트 초기 설정 (대표 팀원 1명)

아래 설정은 대표 팀원이 한 번 진행한다.

1. 초기 `main`을 기준으로 `dev` 브랜치를 생성하고 원격 저장소에 Push한다.
2. GitHub 저장소의 Settings에서 Default branch를 `dev`로 변경한다.
3. 브랜치 보호 규칙 또는 Ruleset을 적용한다.

| 항목 | `dev` | `main` |
|---|---|---|
| PR을 통한 변경만 허용 | 필수 | 필수 |
| 리뷰 승인 수 | 최소 1명 | 다른 팀원 2명 권장 |
| 테스트·검사 통과 | 검사 설정 시 필수 | 검사 설정 시 필수 |
| Force Push·브랜치 삭제 | 금지 | 금지 |

4. 작업 브랜치의 PR에는 Squash Merge를 권장한다. `dev → main` 릴리스 PR에는 Merge commit을 권장하여 브랜치 간 공통 이력을 유지한다.
5. 병합 완료된 작업 브랜치는 GitHub 자동 삭제 설정 또는 리뷰 후 수동 삭제를 사용한다. `dev`와 `main`은 삭제 대상이 아니다.
6. Settings의 Features에서 Issues 기능을 활성화한다. 기본 브랜치인 `dev`에 [.github/ISSUE_TEMPLATE/](.github/ISSUE_TEMPLATE/) 파일이 반영되면 새 Issue에서 팀 양식을 선택할 수 있다.

GitHub 요금제·저장소 공개 여부·권한에 따라 일부 보호 설정을 적용할 수 없을 수 있다. 적용할 수 없는 경우에도 팀 규칙으로 동일하게 준수한다.

## 3. Issue 등록 및 작업 분담

새 기능이나 오류 수정 등 독립적인 개발 작업은 Issue 등록 후 시작한다. Issue는 개발할 작업과 완료 기준을 정하는 티켓이고, PR은 구현 결과의 검토·병합 요청이다.

1. GitHub 저장소의 **Issues → New issue**에서 열린 Issue를 먼저 확인한다.
2. 새로운 작업이면 아래 양식 중 해당 작업에 맞는 양식을 선택한다.
   - [기능 개발](.github/ISSUE_TEMPLATE/feature_request.md): 새로운 기능, 개선 기능
   - [버그 수정](.github/ISSUE_TEMPLATE/bug_report.md): 오류, 오동작 수정
3. 작업 목적, 범위, 완료 조건을 작성하고 오른쪽 Assignees에서 담당자를 지정한다. Label은 적절한 것을 사용한다.
4. 등록된 Issue의 번호(예: #12)를 확인하고 `feat/12-object-detection`처럼 브랜치 이름에 포함한다.
5. 한 Issue에는 기본적으로 하나의 독립적인 작업만 등록한다. 범위가 너무 넓거나 여러 팀원이 병렬 작업해야 한다면 Issue를 분리한다.
6. 개발 완료 전에는 Issue를 열어 두고, PR을 생성해 검토받는다. 완료된 작업은 PR의 `Closes #12`로 연결하여 기본 브랜치 병합 후 종료되도록 한다. 일부만 완료했다면 `Refs #12`로 참조한다.

프로젝트 초기 설정 또는 팀이 합의한 사소한 문서 수정은 Issue 등록을 생략할 수 있다.

## 4. 브랜치 이름

기본 형식: `type/issue-number-task-name`

| 유형 | 목적 | 예시 |
|---|---|---|
| feat | 기능 추가 | `feat/12-object-detection` |
| fix | 오류 수정 | `fix/13-gripper-position` |
| refactor | 동작을 유지하는 코드 구조 개선 | `refactor/14-vision-pipeline` |
| docs | 문서 작업 | `docs/15-setup-guide` |
| test | 테스트 작업 | `test/16-stacking` |
| chore | 환경·설정·의존성 관리 | `chore/17-ros2-setup` |
| hotfix | 긴급 수정 | `hotfix/18-robot-stop` |

- 영문 소문자를 사용하고 단어는 하이픈으로 구분한다.
- 팀원 이름만으로 브랜치를 구분하지 않는다.
- 같은 작업의 수정과 리뷰 반영은 같은 브랜치에서 진행한다.
- Issue 번호를 포함하며, 팀이 합의한 Issue 생략 작업이라면 `docs/setup-guide`와 같이 번호 없이 작성할 수 있다.
- 긴급 수정도 별도 승인된 릴리스 절차가 없다면 일반 작업처럼 `dev`를 기반으로 진행한다.

## 5. 매 작업의 Git 사용 절차

### ① 작업 시작

기존 Issue를 선택하거나 새 Issue를 등록한 뒤 담당자와 완료 조건을 확인한다. 다른 팀원과 작업 범위를 공유하고 같은 파일이나 기능을 동시에 수정할 가능성이 있는지 먼저 확인한다. 아래 명령의 12는 예시이며 실제 생성된 Issue 번호를 사용한다.

```bash
git status --short --branch
git remote -v
git fetch origin
git switch dev
git pull --ff-only origin dev
git status --short --branch
git switch -c feat/12-object-detection
```

작업 트리가 깨끗한 경우에만 위 명령을 진행한다. 로컬에 `dev`가 처음 없고 원격에 존재하면 `git switch --track origin/dev`를 사용한다. 로컬 `dev`가 원격과 분기되거나 앞서 있으면 새 브랜치를 만들기 전에 팀원과 상황을 확인한다.

### ② 코드 작성 및 테스트

- 작업 브랜치에서 필요한 코드만 수정한다.
- 가능한 테스트를 수행하고 실행 환경과 결과를 기록한다.
- 실제 장비에서의 동작 검증은 안전을 확보한 후 실시한다.
- 다른 팀원의 변경사항과 충돌이 있으면 임의로 덮어쓰지 않고 협의한다.

### ③ Commit 및 Push

```bash
git status --short --branch
git diff
git add -- path/to/changed-file
git diff --cached
git commit -m "feat: add object detection"
git push -u origin feat/12-object-detection
```

파일 경로와 브랜치 이름은 자신의 작업에 맞게 바꾼다. 이미 원격 브랜치를 설정한 후 같은 작업을 추가로 Push할 때는 `git push`를 사용한다.

### ④ Pull Request 생성

GitHub에서 다음과 같이 지정한다.

- Base: `dev`
- Compare: 자신의 작업 브랜치
- 제목: 작업 대상의 핵심 변경 사항이 드러나도록 작성
- 본문: 자동으로 표시되는 [팀 PR 작성 양식](.github/pull_request_template.md) 사용
- Reviewer: 다른 팀원 최소 1명

PR 본문에는 변경 이유와 동작 변경 사항, 수정 파일, 실제 테스트 결과, 미실행 또는 실패 항목, 남은 확인 사항과 리뷰 요청을 작성한다.

관련 Issue에는 완료한 경우 `Closes #12`, 일부 작업만 포함한 경우 `Refs #12`를 작성한다. GitHub의 자동 종료 키워드는 대상 브랜치가 기본 브랜치인 경우 동작하므로 기본 브랜치가 `dev`인지 확인한다. Issue를 해결하지 않은 PR에 `Closes`를 쓰지 않는다.

### ⑤ 리뷰 및 병합

다른 팀원이 코드를 검토하고 필요한 수정 사항을 전달한다. 작성자는 기존 작업 브랜치에서 수정 후 다시 Push한다. PR이 승인되고 필요한 검사가 통과하면 팀원이 `dev`로 병합한다. 충돌을 해결할 때에는 두 변경의 목적을 확인한다.

### ⑥ 작업 완료 및 브랜치 정리

PR 병합 여부와 기존 변경사항을 확인한다. 완료 조건을 충족한 Issue의 종료 여부를 확인하고, 자동 종료되지 않았다면 팀원 확인 후 종료한다. 미완료 Issue는 열어 둔다. 다음 작업은 새로운 Issue와 브랜치에서 시작한다.

```bash
git switch dev
git pull --ff-only origin dev
```

이전 작업 브랜치와 관련된 변경이 남지 않았고 PR 병합까지 확인되면 안전하게 브랜치를 정리한다. Squash Merge 이후에는 Git이 로컬 브랜치를 병합되지 않은 것으로 판단할 수 있으므로 강제로 삭제하기 전에 반드시 GitHub PR과 변경사항을 확인한다.

## 6. Commit 메시지 규칙

형식: `type: 변경 내용`

| 예시 | 의미 |
|---|---|
| `feat: add container size classification` | 용기 크기 분류 추가 |
| `fix: correct gripper approach position` | 그리퍼 접근 위치 오류 수정 |
| `refactor: separate detection pipeline` | 인식 코드 구조 개선 |
| `docs: update camera setup guide` | 카메라 설정 문서 수정 |
| `test: add stacking tests` | 적층 테스트 추가 |

변경 내용은 한국어 또는 영어로 짧고 구체적으로 작성한다. 하나의 Commit에는 가능한 한 하나의 논리적인 변경만 담는다.

## 7. main 반영 기준

`dev`의 결과를 시연 가능한 안정 버전으로 판단하면 `dev → main` PR을 생성한다.

- [ ] 주요 기능의 통합 테스트 완료
- [ ] 실제 로봇 시연을 통한 동작 확인
- [ ] 관련 작업자들이 자신의 변경사항을 확인
- [ ] 남은 문제 및 제한 사항을 팀원들과 공유
- [ ] 필요한 리뷰 승인 및 검사 통과

실패하거나 아직 검증되지 않은 사항이 안정 버전의 시연에 영향을 미친다면 `main`에 병합하지 않는다.

## 8. ChatGPT·Codex 사용 규칙

저장소 루트에 있는 [AGENTS.md](AGENTS.md)를 모든 팀원과 공유한다. Codex 등 저장소의 작업 지침을 지원하는 도구는 해당 파일을 읽도록 하고, 일반 ChatGPT를 사용한다면 대화에 파일을 첨부하거나 내용을 프로젝트 지침으로 제공한다.

새 작업을 시작할 때 사용할 예시 요청:

> AGENTS.md와 CONTRIBUTING.md를 읽고 우리 팀의 GitHub 협업 규칙을 따라 작업해줘. 현재 브랜치와 변경사항을 확인하고 관련 Issue가 있는지 먼저 확인해줘. 새 Issue가 필요하면 양식에 맞춰 초안을 작성하고 내 확인을 받아 등록해줘. 실제 Issue 번호를 포함한 작업 브랜치를 최신 dev에서 생성하고, 작업 결과와 테스트 내용을 알려줘. Commit·Push·PR 생성은 내 확인을 받고 진행하며 PR에는 관련 Issue를 연결해줘.

AI는 테스트 결과를 추정해서 작성하거나 다른 팀원의 변경사항을 임의로 덮어쓰면 안 된다.
