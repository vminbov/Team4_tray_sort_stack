# 팀 AI 작업 규칙

이 문서는 3인 Vision 프로젝트에서 ChatGPT, Codex 등 AI가 코드 및 GitHub 작업을 수행할 때 따르는 공통 지침이다. 팀원의 협업 절차는 [CONTRIBUTING.md](CONTRIBUTING.md), PR 작성 형식은 [.github/pull_request_template.md](.github/pull_request_template.md), Issue 작성 형식은 [.github/ISSUE_TEMPLATE/](.github/ISSUE_TEMPLATE/)를 따른다.

## 1. 브랜치 운영

- `main`: 실제 시연 및 팀 검증이 완료된 안정 버전. 직접 작업하거나 Push하지 않는다.
- `dev`: 기본 개발 브랜치. 작업 브랜치의 변경사항을 PR로 통합한다. 직접 작업하거나 Push하지 않는다.
- 작업 브랜치: `dev`에서 분기하여 하나의 독립적인 작업을 수행한다. PR의 대상 브랜치는 항상 `dev`이다.
- 안정 버전 반영 시에만 `dev → main` PR을 생성한다. 최종 통합 검증, 실제 시연 및 작업자 확인을 거쳐 팀원이 병합한다.
- 팀원별 고정 브랜치를 사용하지 않는다. 새 작업마다 새 브랜치를 사용하되, 같은 작업의 수정·리뷰 반영은 기존 작업 브랜치에서 계속한다.

## 2. 브랜치 이름 및 작업 범위

기본 형식: `type/issue-number-task-name` (영문 소문자, 하이픈으로 단어 구분)

| 유형 | 용도 | 예시 |
|---|---|---|
| `feat/` | 기능 추가 | `feat/12-object-detection` |
| `fix/` | 오류 수정 | `fix/13-gripper-position` |
| `refactor/` | 동작을 유지하는 구조 개선 | `refactor/14-vision-pipeline` |
| `docs/` | 문서 수정 | `docs/15-setup-guide` |
| `test/` | 테스트 추가·수정 | `test/16-stacking` |
| `chore/` | 설정·의존성·개발 환경 관리 | `chore/17-ros2-setup` |
| `hotfix/` | 긴급 수정 | `hotfix/18-robot-stop` |

새로운 기능 개발·오류 수정 및 독립적인 개발 작업은 Issue를 먼저 등록하고 실제 Issue 번호를 브랜치 이름에 포함한다. 팀이 합의한 사소한 문서 수정 등 Issue 생략 작업은 `docs/setup-guide` 형식을 사용할 수 있다. 긴급 수정도 기본적으로 `dev`에서 분기하여 동일한 PR 절차를 따른다.

## 3. Issue 관리

- 개발을 시작하기 전에 GitHub에 같은 목적의 열린 Issue가 있는지 확인한다. 중복 등록하지 않으며, 담당자가 다른 작업은 임의로 가져오지 않는다.
- 기존 Issue가 있으면 내용·번호·담당자·완료 조건을 확인한다. 새 Issue가 필요하면 기능 개발에는 [기능 개발 양식](.github/ISSUE_TEMPLATE/feature_request.md), 오류 수정에는 [버그 수정 양식](.github/ISSUE_TEMPLATE/bug_report.md)을 사용한다.
- 새 Issue의 제목, 개발 목적, 작업 범위, 검증 가능한 완료 조건을 사용자에게 제안하고, 요청 또는 승인 후 GitHub에 등록한다. 담당자는 팀이 합의한 사람으로 지정한다.
- 실제로 발급된 Issue 번호를 확인한 뒤 작업 브랜치를 생성한다. 번호를 추측하거나 예시 번호를 그대로 사용하지 않는다.
- 같은 Issue의 추가 수정 및 PR 리뷰 반영은 기존 브랜치를 유지한다. 별개의 기능·오류를 발견했다면 새 Issue 및 별도 브랜치로 분리한다.
- Issue 생성 권한 또는 연결 수단이 없다면 제목과 본문 초안을 제공하고 사용자가 등록한 Issue 번호를 받아 진행한다.

## 4. 작업 시작 전 필수 확인

1. 실제 Git 저장소의 루트와 현재 브랜치, 작업 트리, 원격 저장소를 확인한다.

   ```bash
   git rev-parse --show-toplevel
   git status --short --branch
   git branch --show-current
   git remote -v
   ```

2. 원격 저장소가 팀 프로젝트의 저장소인지 확인한다. 저장소가 맞는지 불확실하거나 `dev`가 아직 없다면 독단적으로 초기화하거나 원격 설정을 변경하지 말고 사용자에게 확인한다.
3. 현재 미커밋 변경사항이나 다른 팀원의 작업이 있으면 소유자와 작업 범위를 확인한다. 변경사항을 보존하며, 임의로 stash, reset, checkout, 덮어쓰기하지 않는다.
4. 새 작업이면 관련 Issue의 번호 및 범위를 확인하고 작업 브랜치 이름을 사용자에게 알린 다음 최신 `dev`에서 분기한다. 같은 작업이면 기존 브랜치를 유지한다. 작업 브랜치 이름이 중복되면 기존 작업에 합류하는 것인지 확인한다.

   ```bash
   # 작업 트리가 깨끗하며 원격 저장소가 확인된 경우에만 실행
   git fetch origin
   git switch dev
   git pull --ff-only origin dev
   git status --short --branch
   git switch -c feat/12-object-detection
   ```

   로컬 `dev`가 없고 `origin/dev`가 있으면 `git switch --track origin/dev`로 생성한다. 로컬 `dev`가 원격보다 앞서거나 분기됐거나 빠른 병합이 실패하면 중단하고 사용자와 해결 방법을 협의한다.

## 5. 작업 중 규칙

- 사용자 요청 범위와 관련된 파일만 수정한다. 무관한 리팩터링이나 포맷 변경을 섞지 않는다.
- 기존 코드, 팀원의 작업 및 프로젝트별 지침을 존중한다. 병합 충돌이 발생하면 양쪽 변경의 의도를 확인하고, 불확실하면 사용자 또는 해당 팀원에게 문의한다.
- API 키, 비밀번호, 토큰, 실제 장비의 민감한 설정 등은 커밋하지 않는다. 대용량 데이터셋, 학습 모델, 영상 및 생성 결과물은 저장소의 추적 정책을 확인하고 필요하면 별도 관리한다.
- 로봇의 실물 구동, 그리퍼 동작, 충돌 가능성이 있는 시험은 사용자와 현장 안전 확인 없이 자동 실행하지 않는다. 가능한 범위에서 정적 검사, 단위 테스트 또는 시뮬레이션을 먼저 수행한다.
- 작업 과정에서 필요한 추가 변경이나 기술적 판단이 있으면 그 이유를 사용자에게 알린다.

## 6. 작업 종료 및 PR

1. 작업 브랜치와 변경사항을 다시 확인한다.

   ```bash
   git status --short --branch
   git diff
   git diff --cached
   git diff --check
   ```

2. 가능한 테스트를 실제로 수행하고, 명령어·환경·결과 및 미실행 사유를 기록한다. 테스트를 실행하지 않았거나 로봇 실기 시연을 하지 않았다면 성공했다고 표시하지 않는다.
3. 변경된 파일, 변경 이유, 테스트 결과, 남은 확인 사항과 추천 Commit 메시지를 사용자에게 제시한다.
4. Commit, Push, PR 생성은 사용자의 명시적인 요청 또는 승인 후 수행한다. 이미 해당 작업의 Commit·Push·PR 생성을 명시적으로 요청했다면 같은 내용의 승인을 중복 요청하지 않는다.
5. 승인된 파일만 선별하여 Stage한다. 무조건 `git add .`을 사용하거나 기존 Stage 항목까지 커밋하지 않는다.

   ```bash
   git add -- path/to/changed-file
   git diff --cached
   git commit -m "feat: add object detection"
   git push -u origin feat/12-object-detection
   ```

6. [.github/pull_request_template.md](.github/pull_request_template.md)의 항목에 따라 PR 제목과 본문을 작성한다. 작업 PR의 Base는 `dev`, Compare는 현재 작업 브랜치로 지정한다. 예시나 채우지 않은 검증 항목을 사실처럼 제출하지 않는다. 관련 Issue를 PR 본문에 연결하고, 그 Issue의 완료 조건을 실제로 충족했다면 `Closes #12` 형식으로 작성한다. 일부만 구현한 경우에는 `Refs #12`로 참조하고 Issue를 열어 둔다. 실제 Issue 번호를 사용한다.
7. PR은 다른 팀원 최소 1명의 확인을 받은 후 팀 규칙에 따라 병합한다. `main` 반영 PR은 두 팀원의 검토를 권장하며 실제 시연·작업자 확인이 끝나야 한다.
8. PR 병합은 AI가 독단적으로 하지 않는다. `dev`가 기본 브랜치일 때 완료된 Issue에 대한 PR이 `dev`로 병합되면 GitHub의 종료 키워드로 Issue가 자동 종료될 수 있다. 병합 후 Issue의 완료 조건과 종료 여부를 확인한다. 자동 종료되지 않았다면 사용자 확인 없이 임의 종료하지 않는다. 병합 후 브랜치 삭제 역시 사용자 승인 또는 설정된 GitHub 자동 삭제에 따른다.

## 7. 금지 및 보호 사항

- `main`, `dev`에 직접 Commit, Push 또는 직접 병합.
- 사용자의 승인 없는 원격 저장소 변경, Issue 등록·담당자 변경·종료, PR 병합, 브랜치 삭제.
- `git push --force`, `git push --force-with-lease`, `git reset --hard`, `git clean -fd` 등 기존 작업이나 이력을 훼손할 수 있는 명령의 무단 실행.
- 다른 팀원의 코드나 사용자 변경사항을 임의 삭제·덮어쓰기.
- 승인·검증·테스트 결과를 추측하거나 허위로 작성.
- 브랜치 보호 또는 필수 리뷰 조건을 우회하는 행위.

규칙과 실제 저장소 상태가 충돌하거나 권한이 부족하면 작업을 중단하고 사용자에게 현재 상태와 안전한 다음 조치를 알린다.
