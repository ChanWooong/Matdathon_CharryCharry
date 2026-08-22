// 아맞다 해야해 — Aspire AppHost
// FastAPI(백엔드) 한 컨테이너가 API와 빌드된 React 정적 파일을 함께 서빙한다.
// 배포 대상은 Azure Container Apps (필수 제약 2️⃣: Azure 전용).

var builder = DistributedApplication.CreateBuilder(args);

// Azure for Students 구독에서 aspire-dashboard 컴포넌트 프로비저닝이 실패해서 꺼둔다.
// 관측은 Container Apps 의 Log Analytics 로 대신한다.
builder.AddAzureContainerAppEnvironment("aca").WithDashboard(false);

var web = builder.AddViteApp("web", "../../client");

// Copilot SDK 인증 토큰. 배포 시 Container Apps 의 시크릿으로 들어간다.
var githubToken = builder.AddParameter("github-token", secret: true);

var api = builder.AddUvicornApp("api", "../../server", "app.main:app")
    .WithHttpEndpoint(env: "PORT")
    .WithHttpHealthCheck("/api/health")
    .WithExternalHttpEndpoints()
    .WithEnvironment("AGENT_MODE", "copilot")
    .WithEnvironment("GITHUB_TOKEN", githubToken);

// 배포 시 Vite 빌드 결과를 백엔드 컨테이너의 ./static 으로 복사한다.
api.PublishWithContainerFiles(web, "./static");

builder.Build().Run();
