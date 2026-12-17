# InvestMatch VDR 위협 모델 (STRIDE 기반 초안)

- **상태:** 설계 검토 초안 · 제품 기본값 일부 결정됨 · 실제 코드 보안 감사 아님
- **대상:** Next.js UI, FastAPI API, PostgreSQL(잠정), 비공개 객체 저장소(잠정), 작업 큐(후보), 향후 Python 분석 worker와 외부 모델 공급자
- **중요:** 지금 구현된 것은 health-only API와 개발 UI입니다. 아래는 향후 데이터룸 구현의 위협과 통제 요구입니다.

## 1. 보호 자산 및 신뢰 경계

| 자산 | 기밀성/무결성/가용성 요구 | 주요 경계 |
|---|---|---|
| 회사/투자자 계정·세션·룸 멤버십 | 세션 탈취 방지, 역할 변경 무결성 | 브라우저 ↔ API, identity provider ↔ API |
| 원본 문서·버전·미리보기 | 높은 기밀성, 버전/승인 무결성, 복구 가능성 | API ↔ object storage, 변환 worker ↔ 격리 작업공간 |
| ACL·초대·NDA 상태 | 높은 무결성, 잘못된 grant 금지 | 브라우저 입력 ↔ 권한 정책 ↔ DB |
| Q&A/실사 요청 | 룸/투자자 범위 기밀성, 변경 이력 | 투자자 ↔ API ↔ room-scoped records |
| 분석 텍스트·임시파일·프롬프트 | 원문과 동등한 기밀성, 제한 보존 | VDR API ↔ queue ↔ analysis worker ↔ model provider |
| findings/요약/보고서/인용 | 파생 원문으로 취급, 현재 원문 ACL 적용 | worker 출력 ↔ 저장소 ↔ 투자자 UI/export |
| 감사 이벤트·백업·시크릿 | 위변조 방지, 최소 접근, 보안 복구 | 운영자/CI ↔ 로그·백업·secret manager |

## 2. 공격자 및 오용 가정

- 악의적 또는 실수한 외부 투자자가 다른 회사/투자자의 객체 ID를 추측·교체한다.
- 초대 링크/세션/브라우저가 유출되거나 계정이 탈취된다.
- 회사 내부 업로더가 의도치 않게 초안/잘못된 버전을 공개한다.
- 악성/손상 문서가 PDF/Office 변환기, OCR, LLM을 공격하거나 프롬프트를 주입한다.
- 작업자나 관리자 계정/서비스 credential이 과도한 권한을 갖거나 유출된다.
- 외부 LLM 제공자/게이트웨이/의존 패키지/CI 파이프라인이 위험원이 될 수 있다.
- 일반적인 서비스 과부하, 비용 소모, 대량 다운로드 시도가 발생한다.

## 3. STRIDE 위협 및 필수 통제

| ID / STRIDE | 시나리오 및 영향 | 필수 설계 통제 | 검증 증거/테스트 |
|---|---|---|---|
| T-01 Spoofing | 투자자 계정/초대 토큰을 탈취해 룸 입장 | 검증 이메일, 안전한 세션·토큰 저장, 초대 1회/만료/회수, 관리자 MFA, 위험 기반 재인증 | 만료/회수 토큰 replay, 세션 fixation/logout, 계정 상태 테스트 |
| T-02 Tampering | 클라이언트가 `organization_id`, `room_id`, `role`, `document_id`를 바꿔 권한 상승 | 클라이언트 소유권/역할 입력 신뢰 금지; 서버에서 membership/ownership 조회; 중앙 policy service | IDOR 테스트 모든 객체 ID 교체, role escalation mutation 거부 |
| T-03 Repudiation | 누가 문서를 봤거나 공개했는지 부인, 로그 변조 | append-oriented audit, actor/request/object/version/action/result/time 기록, 일반 사용자 수정 금지, 로그 접근 자체 감사 | view/download/publish/revoke 로그 검증, tamper/privilege 테스트 |
| T-04 Information Disclosure | 다른 테넌트 파일·목록·미리보기·검색·캐시/오류 메시지 노출 | deny-by-default, tenant-scoped DB query, 매 요청 ACL, 짧은 signed URL 또는 API proxy, 캐시 분리, 균일한 오류 응답 | cross-tenant/room/investor 테스트, CDN/cache key, direct URL 접근 검사 |
| T-05 Denial of Service | 대용량 파일, 압축 폭탄, 병렬 OCR/LLM 요청으로 서비스/비용 고갈 | 업로드 크기/시간/quota, rate limit, queue concurrency, per-room budget, timeouts, cancel, parser sandbox | 과대/악성 샘플, 연속 작업, 큐 정체·취소·비용 상한 테스트 |
| T-06 Elevation of Privilege | 업로더가 공개 승인/초대/룸 관리자 권한을 얻거나 지원자가 임의 접근 | 역할 분리, 최소권한, 승인 단계, high-risk action 재인증/이중 승인 후보, break-glass 기본 비활성 | 역할별 mutation matrix, privilege escalation, support access negative tests |
| T-07 Cross-tenant derived data leak | 원문 접근 회수 후 분석 finding/인용/내보내기에서 문구가 계속 노출 | 파생 데이터도 민감 취급, finding별 source IDs/version, 렌더링 때 현재 ACL 재검사; 기본 숨김 | ACL 회수 전/후 보고서·인용·검색·export 회귀 테스트 |
| T-08 Malicious document/parser attack | Office/PDF exploit, HTML/SVG script, zip bomb, path traversal가 API/worker 침해 | 원본 비공개, allowlist/실제 MIME 확인, AV, 변환기 격리·저권한·egress 네트워크 제한, fail-closed, 안전한 산출물 | EICAR/손상 문서/매크로/SVG/zip bomb test corpus, scanner fail test |
| T-09 Prompt injection / model exfiltration | 문서 내 지시가 모델/도구를 조종해 다른 문서/인터넷으로 데이터 전송 | 문서 텍스트를 untrusted input으로 격리, tool allowlist/최소 도구, worker job-scoped file grant, 외부 action 차단, provider consent | 주입 문서 평가, 경계 밖 파일/네트워크 접근 시도 거부 |
| T-10 Provider / supply-chain exposure | 외부 모델 처리지역/보존정책이 고객 동의와 다름; dependency/CI compromise | provider 목록 승인, 데이터 전송 사전 고지, 계약/보존 설정, secret manager, pinned/checked dependencies, SBOM, CI permissions 최소화 | mock provider egress test, secret scanning, dependency audit, build provenance |
| T-11 Workflow/race condition | 권한 회수와 이미 발급된 URL/동시 분석 작업 사이 시간차로 접근 | worker job scoped grant 만료, URL TTL 짧게, revocation strategy 문서화, 작업 취소/결과 접근 재인가 | revoke 중 다운로드/worker 실행 race test |
| T-12 Backup/log leakage | 백업, 추출 텍스트, 임시파일에 원문이 장기 잔류 | 암호화/접근분리/보존주기, 파생 캐시 삭제, 복구시험, 로그 민감값 필터 | deletion/restore test, backup access review, secret/PII log scan |

## 4. 위험도 기반 출시 차단 조건

아래 중 하나라도 실패하면 실제 비밀자료 파일럿을 중지합니다.

- 조직/룸/투자자 교차 접근 테스트에서 한 건이라도 비인가 응답/데이터 유출.
- 공개 버킷, 영구 공개 파일 URL, 권한 검사 없는 preview/download/report route 발견.
- 초대 회수/계정 비활성화 이후 새 API 요청이 차단되지 않음.
- 검사/변환/추출 실패 파일이 투자자에게 공개되거나 `success/clean`으로 표시.
- 보고서/인용/검색/캐시가 원문 ACL 변경을 무시함.
- 운영 credential, 실제 고객문서 또는 허가 없는 민감문서가 테스트/로그/저장소에 포함.
- AI 데이터의 외부 전송 대상/보존정책/동의가 승인되지 않음.

## 5. 개발 순서별 보안 게이트

1. **설계:** identity provider, 세션, 역할, 권한 상속, 다운로드, MFA, 초대 만료, 데이터 분류를 승인.
2. **API/DB:** 중앙 policy, organization/room scoping, IDOR 테스트를 UI보다 먼저 구축.
3. **스토리지:** 비공개 버킷, opaque key, scan/quarantine, 서명 URL TTL/회수 방식 테스트.
4. **분석:** opt-in, job-scoped immutable input list, isolated worker, provider egress policy, provenance, cancel/delete.
5. **파일럿:** synthetic/허가된 자료 → 독립 보안 검토 → 제한된 실제자료. 관리자 MFA·모니터링·지원/사고절차 포함.

## 6. 아직 결정되지 않은 사항

- 실제 InvestMatch identity/organization/tenant 구조 (소스 연결 전 미확인)
- 인증 공급자/세션 방식, 이메일 도메인 검증, 초대 만료기간
- Object storage/KMS/provider/region과 백업 보존·삭제 기간
- Malware scanner/Office/PDF sandbox 기술과 장애 시 처리
- LLM provider, data retention/training, 비용 상한, 고객 consent language
- 룸 종료 이후 원문/파생 분석/로그 보존 기간과 NDA 문구/효력

**주의:** 이 초안은 STRIDE 계획표이지 침투시험 결과, 보안 인증, 완전한 위험 제거 보증이 아닙니다.
