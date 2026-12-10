# Better Life Blogger AI

## 설치
ZIP을 풀고 main.py, requirements.txt, README.md 및 숨김 폴더 .github/workflows/blog.yml을 저장소 루트에 업로드합니다. ZIP 자체를 업로드하지 마세요. 모바일에서 숨김 폴더 업로드가 안 되면 GitHub Add file > Create new file에서 `.github/workflows/blog.yml` 경로를 입력하고 파일 내용을 붙여넣습니다.

## 실행
Actions > Better Life Blogger AI > Run workflow > preview. 결과 artifact에서 HTML과 metadata 확인. 다음 draft 실행 후 Blogger 초안 확인. publish는 실제 공개 발행입니다. 자동 발행은 Settings > Secrets and variables > Actions > Variables에서 AUTO_PUBLISH=true 등록 후에만 실행됩니다. 해제하려면 false로 변경하세요. UTC 00/13/17시 (미국 동부 겨울 19/8/12시, 여름 20/9/13시) 실행, GitHub 일정 지연 가능. 기존 게시물 포함 일일 3개 제한은 게시일 기준입니다.

## 범위 및 제한
5개 Secrets 사용. Gemini 모델이 계정에서 제공되지 않으면 GEMINI_MODEL 변수에 사용 가능한 모델 ID 설정. 무료 한도는 보장되지 않으므로 유료 결제 및 Actions 사용량 확인. Google Trends RSS 실패 시 일반 주제로 전환. 구조 및 제목 유사도 검사만 수행하며 사실 검증이나 검색량 분석은 수행하지 않습니다. 이미지, Analytics/Search Console 성과 학습, Blogger 검색 설명 직접 설정은 미구현입니다(설명은 artifact에 저장). 초안 검토 후 공개 권장. 실제 인증과 외부 API 테스트는 사용자 환경에서 필요합니다. POST는 중복 방지를 위해 자동 재시도하지 않습니다.
