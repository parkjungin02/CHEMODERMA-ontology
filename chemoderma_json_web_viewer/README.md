# ChemoDERMA JSON Web Viewer (static)

## 1) 실행 (로컬)
1. 이 폴더로 이동
2. 아래 실행
   - Python: `python -m http.server 8000`
3. 브라우저에서 접속
   - `http://localhost:8000`

## 2) 배포 (GitHub Pages)
- repo 생성 후 파일 업로드
- Settings → Pages → Deploy from branch
- 루트에 `index.html`이 있으므로 바로 뜸

## 3) JSON 재생성 (엑셀 업데이트 시)
`excel_to_json.py`를 실행하면 `chemoderma_tree.json`, `chemoderma_flat.json`이 갱신됨.
