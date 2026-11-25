#!/usr/bin/env bash
# Vercel "Ignored Build Step": 종료 코드 0 = 빌드 건너뜀, 1 = 빌드 진행.
# 문서만 바뀐 푸시는 빌드할 필요가 없다. 판단이 애매하면 항상 빌드한다(배포가 안 되는 쪽이 더 위험하다).
# 주의: 건너뛴 배포도 "취소된 배포"로 남아 Hobby의 하루 100번에 들어가는 것으로 보인다.
#       횟수를 아끼는 것은 vercel.json의 git.deploymentEnabled(docs/ 브랜치는 배포 자체를 안 만듦)다.
set -u

branch="${VERCEL_GIT_COMMIT_REF:-}"
case "$branch" in
  docs/*) echo "docs/ 브랜치($branch): 빌드 건너뜀"; exit 0 ;;
esac

base="${VERCEL_GIT_PREVIOUS_SHA:-}"
if [ -z "$base" ] || ! git cat-file -e "${base}^{commit}" 2>/dev/null; then
  echo "비교할 이전 배포 커밋이 없음: 빌드 진행"
  exit 1
fi

if ! changed="$(git diff --name-only "$base" HEAD)"; then
  echo "바뀐 파일을 확인하지 못함: 빌드 진행"
  exit 1
fi

if [ -z "$changed" ]; then
  echo "바뀐 파일 없음: 빌드 진행"
  exit 1
fi

# 문서(docs/, interviews/, *.md)가 아닌 파일이 하나라도 있으면 빌드한다.
if printf '%s\n' "$changed" | grep -qvE '^(docs/|interviews/)|\.md$'; then
  echo "코드·설정 변경 있음: 빌드 진행"
  exit 1
fi

echo "문서만 바뀜: 빌드 건너뜀"
exit 0
