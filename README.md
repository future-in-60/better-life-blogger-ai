# Better Life Blogger AI V2
기존 V1 기반 업데이트. 기존 Secrets 7개 유지. ZIP을 풀고 main.py, images.py, requirements.txt, README.md, .github/workflows/blog.yml을 기존 저장소에 덮어쓰기.
Actions에서 preview 실행 후 article-preview 다운로드. article.html과 jpg를 같은 폴더에서 확인. 이후 draft 실행. AUTO_PUBLISH=true 설정 전 검수 필수.
이미지 공개 업로드는 기본 비활성화. Pixabay 및 GitHub 이용 조건과 이미지별 권리를 확인한 뒤에만 IMAGE_HOSTING_APPROVED=true 설정. 원본 대신 편집된 이미지 사용이 자동으로 라이선스 준수를 보장하지는 않음. 이미지 실패 시 텍스트로 진행. API 요청은 실제 계정에서 검증 필요. Pixabay 검색 캐싱 및 이미지 중복 방지, 외부 자료 검증, 분석 피드백, 테마 개선, 복수 이미지 등은 미구현. 현재 버전은 V2 초기 테스트판.
