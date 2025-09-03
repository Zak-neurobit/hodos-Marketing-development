<metadata>
purpose: Complete technical overview of HODOS Marketing platform architecture
type: system-architecture
language: python
dependencies: FastAPI, PostgreSQL, Redis, Next.js, OpenAI
last-updated: 2025-01-03
</metadata>

<overview>
HODOS Marketing is an AI-powered marketing automation platform built on a production-grade microservices architecture. The platform provides 60+ specialized AI agents for autonomous marketing campaign management across 15+ advertising platforms, with specific focus on legal industry requirements and compliance.
</overview>

<architecture>
<layer name="presentation" type="web">
  <component name="frontend" technology="Next.js 15">
    <purpose>React-based dashboard for campaign management and analytics</purpose>
    <features>
      <feature>Real-time campaign monitoring</feature>
      <feature>AI agent orchestration interface</feature>
      <feature>Legal compliance validation forms</feature>
      <feature>Multi-tenant workspace management</feature>
    </features>
  </component>
</layer>

<layer name="api-gateway" type="middleware">
  <component name="fastapi-gateway" technology="FastAPI">
    <purpose>Centralized API management with security and routing</purpose>
    <endpoints>40+ REST API routers</endpoints>
    <middleware>
      <security>JWT authentication, rate limiting, CORS</security>
      <monitoring>Prometheus metrics, OpenTelemetry tracing</monitoring>
      <validation>Smart input validation, SQL injection protection</validation>
    </middleware>
  </component>
</layer>

<layer name="business-logic" type="services">
  <component name="ai-agents" technology="LangGraph + CrewAI">
    <purpose>Specialized AI agents for marketing tasks</purpose>
    <agent-categories>
      <category name="platform-integration" count="15">
        <agents>Google Ads, Facebook Ads, TikTok Ads, LinkedIn Ads, YouTube Ads</agents>
      </category>
      <category name="content-generation" count="12">
        <agents>Copywriter, Blog Writer, Video Script, Email Copy</agents>
      </category>
      <category name="legal-industry" count="20">
        <agents>Personal Injury, Criminal Defense, Family Law, Immigration</agents>
      </category>
      <category name="analytics" count="8">
        <agents>Performance Analyst, Attribution Analyst, ROI Maximizer</agents>
      </category>
      <category name="automation" count="10">
        <agents>Campaign Strategy, Budget Optimizer, Retargeting Strategist</agents>
      </category>
    </agent-categories>
  </component>
  
  <component name="platform-integrations" technology="REST APIs">
    <purpose>Direct API connections to advertising platforms</purpose>
    <integrations>
      <platform name="Google Ads API" version="v15" status="production" />
      <platform name="Facebook Marketing API" version="v18" status="production" />
      <platform name="TikTok Marketing API" version="v1.3" status="production" />
      <platform name="LinkedIn Marketing API" version="v2" status="production" />
      <platform name="YouTube Data API" version="v3" status="production" />
      <platform name="GoHighLevel API" version="v1" status="production" />
    </integrations>
  </component>
</layer>

<layer name="data-storage" type="persistence">
  <component name="primary-database" technology="PostgreSQL 16">
    <purpose>Transactional data storage with optimization for law firm operations</purpose>
    <schemas>
      <schema name="user_management">User accounts, workspaces, authentication</schema>
      <schema name="campaign_data">Campaigns, ad groups, keywords, performance metrics</schema>
      <schema name="law_firm_data">Cases, clients, practice areas, compliance records</schema>
      <schema name="ai_operations">Agent tasks, workflow states, execution logs</schema>
    </schemas>
    <optimization>
      <pool-size>50 base + 100 overflow</pool-size>
      <connection-recycle>1800 seconds</connection-recycle>
      <circuit-breaker>5 failure threshold</circuit-breaker>
    </optimization>
  </component>
  
  <component name="cache-layer" technology="Redis 7">
    <purpose>High-performance caching and session management</purpose>
    <use-cases>
      <cache>API response caching, query result caching</cache>
      <session>User sessions, temporary tokens</session>
      <pubsub>Real-time notifications, agent communication</pubsub>
      <rate-limiting>API rate limiting, DDoS protection</rate-limiting>
    </use-cases>
  </component>
</layer>
</architecture>

<legal-compliance>
<framework name="attorney-advertising-compliance">
  <purpose>Ensures all marketing campaigns comply with state bar advertising rules</purpose>
  <components>
    <component name="content-validation">
      <rules>Attorney advertising disclaimers, outcome statements, testimonial compliance</rules>
      <automation>Automated review of ad copy before publication</automation>
    </component>
    <component name="conflict-checking">
      <rules>Client conflict identification, privilege protection</rules>
      <integration>Legal software integrations (Clio, MyCase, Practice Panther)</integration>
    </component>
    <component name="audit-logging">
      <rules>Complete audit trail of all marketing activities</rules>
      <retention>7-year retention policy for legal compliance</retention>
    </component>
  </components>
</framework>
</legal-compliance>

<security>
<framework name="enterprise-security">
  <authentication>
    <method>JWT tokens with refresh rotation</method>
    <mfa>TOTP-based multi-factor authentication</mfa>
    <sso>Google OAuth, Microsoft Azure AD integration</sso>
  </authentication>
  
  <authorization>
    <model>Role-based access control (RBAC)</model>
    <granularity>Workspace-level permissions, feature-level access</granularity>
    <audit>Complete access logging and review capabilities</audit>
  </authorization>
  
  <data-protection>
    <encryption>AES-256 at rest, TLS 1.3 in transit</encryption>
    <compliance>GDPR, CCPA, HIPAA-ready for legal industry</compliance>
    <backup>Automated encrypted backups with disaster recovery</backup>
  </data-protection>
  
  <threat-protection>
    <ddos>Rate limiting with exponential backoff</ddos>
    <injection>Parameterized queries, input sanitization</injection>
    <headers>Security headers, HSTS, CSP enforcement</headers>
  </threat-protection>
</framework>
</security>

<monitoring>
<observability name="production-monitoring">
  <metrics>
    <system>Prometheus metrics collection</system>
    <business>Campaign performance, ROI tracking, conversion metrics</business>
    <alerts>Automated alerting for system and business metrics</alerts>
  </metrics>
  
  <tracing>
    <system>OpenTelemetry distributed tracing</system>
    <sampling>1% sampling rate in production</sampling>
    <export>Jaeger for trace visualization and analysis</export>
  </tracing>
  
  <logging>
    <format>Structured JSON logging</format>
    <levels>DEBUG, INFO, WARN, ERROR with context</levels>
    <aggregation>Centralized logging with search capabilities</aggregation>
  </logging>
  
  <health-checks>
    <endpoints>/health, /health/live, /health/ready</endpoints>
    <dependencies>Database, Redis, external API connectivity</dependencies>
    <automation>Automated failover and recovery</automation>
  </health-checks>
</observability>
</monitoring>

<scalability>
<horizontal-scaling>
  <api-servers>
    <deployment>Kubernetes with auto-scaling</deployment>
    <load-balancing>NGINX with health checks</load-balancing>
    <capacity>Supports 10,000+ concurrent users</capacity>
  </api-servers>
  
  <database>
    <read-replicas>Read/write splitting for query optimization</read-replicas>
    <connection-pooling>Optimized for 100+ law firm organizations</connection-pooling>
    <partitioning>Time-based partitioning for large data sets</partitioning>
  </database>
  
  <caching>
    <redis-cluster>Redis clustering for high availability</redis-cluster>
    <cdn>CloudFront for static asset delivery</cdn>
    <edge-caching>Edge caching for global performance</edge-caching>
  </caching>
</horizontal-scaling>
</scalability>

<performance>
<targets name="production-sla">
  <api-response>99th percentile under 100ms</api-response>
  <ai-generation>Average 3 seconds for content generation</ai-generation>
  <uptime>99.99% availability with automatic failover</uptime>
  <throughput>10,000+ requests per minute sustained</throughput>
</targets>

<optimization>
  <database>
    <indexing>Optimized indexes for law firm query patterns</indexing>
    <connection-management>Circuit breaker pattern for resilience</connection-management>
    <query-optimization>Slow query monitoring and optimization</query-optimization>
  </database>
  
  <caching>
    <layers>Multi-layer caching (Redis, CDN, application)</layers>
    <strategies>Cache-aside, write-through patterns</strategies>
    <invalidation>Smart cache invalidation for data consistency</invalidation>
  </caching>
  
  <ai-optimization>
    <model-caching>Response caching for repeated AI requests</model-caching>
    <batch-processing>Batch AI requests for efficiency</batch-processing>
    <fallback-strategies>Graceful degradation when AI services unavailable</fallback-strategies>
  </ai-optimization>
</optimization>
</performance>

<deployment>
<environments>
  <environment name="development">
    <database>SQLite for local development</database>
    <ai-services>Mock responses for testing</ai-services>
    <monitoring>Console logging, basic metrics</monitoring>
  </environment>
  
  <environment name="staging">
    <database>PostgreSQL with limited connections</database>
    <ai-services>Sandboxed AI API access</ai-services>
    <monitoring>Full monitoring stack for testing</monitoring>
  </environment>
  
  <environment name="production">
    <database>PostgreSQL with HA configuration</database>
    <ai-services>Production AI API access with rate limiting</ai-services>
    <monitoring>Full observability with alerting</monitoring>
    <security>All security features enabled and hardened</security>
  </environment>
</environments>

<infrastructure>
  <containerization>Docker containers with multi-stage builds</containerization>
  <orchestration>Kubernetes with Helm charts</orchestration>
  <ci-cd>GitHub Actions with automated testing and deployment</ci-cd>
  <secrets>Kubernetes secrets management</secrets>
  <networking>Service mesh with Istio for advanced traffic management</networking>
</infrastructure>
</deployment>

<integration-points>
<external-apis>
  <advertising-platforms>
    <google-ads>Direct API integration with OAuth2 authentication</google-ads>
    <facebook-meta>Marketing API with business verification</facebook-meta>
    <tiktok-business>TikTok for Business API integration</tiktok-business>
    <linkedin-marketing>LinkedIn Marketing Developer Platform</linkedin-marketing>
  </advertising-platforms>
  
  <legal-software>
    <clio>Practice management integration</clio>
    <mycase>Case management synchronization</mycase>
    <practice-panther>Client and matter management</practice-panther>
    <timesolv>Time tracking and billing integration</timesolv>
  </legal-software>
  
  <business-tools>
    <gohighlevel>CRM and marketing automation</gohighlevel>
    <stripe>Payment processing and billing</stripe>
    <sendgrid>Transactional email delivery</sendgrid>
    <aws-s3>File storage and document management</aws-s3>
  </business-tools>
</external-apis>

<webhooks>
  <inbound>Platform notifications, payment events, legal software updates</inbound>
  <outbound>Campaign status updates, compliance alerts, performance notifications</outbound>
  <security>HMAC signature verification, IP whitelisting</security>
</webhooks>
</integration-points>