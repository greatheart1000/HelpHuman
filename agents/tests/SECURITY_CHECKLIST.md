# HelpNet Security Checklist

Use this checklist for all releases and security reviews.

---

## Web Application Security (OWASP Top 10)

### A01:2021 – Broken Access Control
- [ ] Users can only access their own data
- [ ] Admin endpoints properly protected
- [ ] API endpoints verify ownership before modification
- [ ] No direct object reference without authorization
- [ ] Proper CORS configuration
- [ ] File upload access controls implemented

### A02:2021 – Cryptographic Failures
- [ ] All sensitive data encrypted at rest
- [ ] TLS 1.3 enforced for all connections
- [ ] Strong encryption algorithms (AES-256)
- [ ] Passwords hashed with bcrypt/argon2
- [ ] No hardcoded credentials
- [ ] API keys in environment variables

### A03:2021 – Injection (SQL, NoSQL, OS, LDAP)
- [ ] Parameterized queries for all DB access
- [ ] Input validation and sanitization
- [ ] ORM usage to prevent SQL injection
- [ ] No string concatenation for queries
- [ ] Stored procedures with parameters
- [ ] XSS filtering enabled

### A04:2021 – Insecure Design
- [ ] Threat modeling conducted
- [ ] Business logic vulnerabilities tested
- [ ] Rate limiting on all public APIs
- [ ] Anti-automation for sensitive operations
- [ ] Fraud detection rules in place
- [ ] Transaction integrity checks

### A05:2021 – Security Misconfiguration
- [ ] Default credentials changed
- [ ] Error messages don't leak information
- [ ] Debug mode disabled in production
- [ ] Security headers configured
- [ ] Unnecessary features disabled
- [ ] Regular security updates applied

### A06:2021 – Vulnerable and Outdated Components
- [ ] Dependency scanning automated
- [ ] No known critical vulnerabilities
- [ ] Components regularly updated
- [ ] Unused dependencies removed
- [ ] Supply chain security verified
- [ ] Vendor security assessed

### A07:2021 – Identification and Authentication Failures
- [ ] Strong password policy enforced
- [ ] Multi-factor authentication available
- [ ] Session timeout configured
- [ ] Secure session management
- [ ] No credential stuffing vulnerabilities
- [ ] Account lockout after failed attempts

### A08:2021 – Software and Data Integrity Failures
- [ ] Code signing for deployments
- [ ] Immutable infrastructure
- [ ] Verify data integrity
- [ ] Secure update channels
- [ ] CI/CD pipeline security
- [ ] Dependency signature verification

### A09:2021 – Security Logging and Monitoring Failures
- [ ] All authentication attempts logged
- [ ] Authorization failures logged
- [ ] Suspicious activity alerts
- [ ] Log integrity protected
- [ ] Centralized logging
- [ ] Regular log review

### A10:2021 – Server-Side Request Forgery (SSRF)
- [ ] URL validation for user input
- [ ] Network segmentation
- [ ] Disable unnecessary HTTP redirects
- [ ] Request rate limiting
- [ ] Allowlist for external URLs

---

## API Security

### Authentication & Authorization
- [ ] JWT tokens properly signed and verified
- [ ] Token expiration configured (< 1 hour)
- [ ] Refresh token rotation
- [ ] Scope-based access control
- [ ] API key authentication for services

### Input Validation
- [ ] Schema validation for all inputs
- [ ] Type checking enforced
- [ ] Length limits enforced
- [ ] Special character handling
- [ ] File type validation

### Output Encoding
- [ ] JSON encoding for API responses
- [ ] HTML escaping for web views
- [ ] No sensitive data in responses
- [ ] Consistent error responses

### Rate Limiting
- [ ] Per-IP rate limiting
- [ ] Per-user rate limiting
- [ ] Different limits for different endpoints
- [ ] Rate limit headers in responses

---

## AI/ML Security

### Prompt Injection Prevention
- [ ] Input sanitization for AI prompts
- [ ] System prompt separation
- [ ] Prompt injection testing
- [ ] Output validation

### Content Safety
- [ ] Harmful content filters
- [ ] PII detection and redaction
- [ ] Hate speech detection
- [ ] Misinformation detection

### Hallucination Prevention
- [ ] Fact-checking mechanisms
- [ ] Confidence thresholding
- [ ] Source attribution
- [ ] Uncertainty communication

### Data Privacy
- [ ] No training on user data without consent
- [ ] Data retention policies
- [ ] Right to deletion
- [ ] GDPR compliance

---

## Business Logic Security

### Fraud Prevention
- [ ] Fake payment callback detection
- [ ] Duplicate transaction prevention
- [ ] Suspicious activity detection
- [ ] Blacklist mechanism
- [ ] Transaction limits

### Trust & Verification
- [ ] Real-name verification
- [ ] Credit score system
- [ ] Review moderation
- [ ] Reporting mechanism
- [ ] Appeals process

### Payment Security
- [ ] PCI DSS compliance
- [ ] Payment provider verification
- [ ] Refund validation
- [ ] Financial audit trail

---

## Data Protection

### Data Classification
- [ ] Data inventory maintained
- [ ] Classification labels applied
- [ ] Handling procedures defined
- [ ] Retention schedules

### Encryption
- [ ] Data encrypted at rest
- [ ] Data encrypted in transit
- [ ] Key management procedures
- [ ] Key rotation policy

### Access Control
- [ ] Principle of least privilege
- [ ] Access request process
- [ ] Regular access reviews
- [ ] Offboarding procedures

### Data Backup
- [ ] Regular automated backups
- [ ] Backup encryption
- [ ] Off-site storage
- [ ] Restoration tested

---

## Infrastructure Security

### Network Security
- [ ] Network segmentation
- [ ] Firewall rules configured
- [ ] Intrusion detection
- [ ] DDoS protection
- [ ] VPN for admin access

### Server Hardening
- [ ] Minimal attack surface
- [ ] Security baselines applied
- [ ] Regular patching
- [ ] Vulnerability scanning
- [ ] Configuration management

### Container Security
- [ ] Image scanning
- [ ] Minimal base images
- [ ] No running as root
- [ ] Resource limits
- [ ] Network policies

### Cloud Security
- [ ] IAM policies configured
- [ ] Security groups locked down
- [ ] Encryption enabled
- [ ] Audit logging
- [ ] Compliance certifications

---

## Compliance

### Legal Compliance
- [ ] Data privacy laws (GDPR, CCPA)
- [ ] Consumer protection laws
- [ ] E-commerce regulations
- [ ] Payment industry standards
- [ ] Industry-specific regulations

### Public Welfare Platform Requirements
- [ ] Vulnerable user protections
- [ ] Accessibility standards
- [ ] Content moderation
- [ ] Crisis intervention
- [ ] Transparency reporting

### Documentation
- [ ] Security policy documented
- [ ] Incident response plan
- [ ] Data processing agreement
- [ ] Privacy policy
- [ ] Terms of service

---

## Testing

### Security Testing
- [ ] SAST completed
- [ ] DAST completed
- [ ] Penetration testing completed
- [ ] Dependency scanning completed
- [ ] Configuration review completed

### AI Testing
- [ ] Harmful content tests passed
- [ ] Prompt injection tests passed
- [ ] Hallucination tests passed
- [ ] Privacy tests passed
- [ ] Performance tests passed

### Performance Testing
- [ ] Load testing completed
- [ ] Stress testing completed
- [ ] Scalability verified
- [ ] Recovery tested
- [ ] Monitoring configured

---

## Incident Response

### Preparedness
- [ ] Incident response team identified
- [ ] Response procedures documented
- [ ] Communication channels established
- [ ] Backup contacts maintained
- [ ] Escalation paths defined

### Detection & Analysis
- [ ] Monitoring configured
- [ ] Alerting configured
- [ ] Log analysis capability
- [ ] Threat intelligence feeds
- [ ] Anomaly detection

### Containment & Recovery
- [ ] Isolation procedures
- [ ] Backup restoration
- [ ] System rebuild procedures
- [ ] Communication templates
- [ ] Post-incident review

---

## Sign-off

| Role | Name | Signature | Date |
|------|------|-----------|------|
| Developer | | | |
| QA Engineer | | | |
| Security Lead | | | |
| Product Owner | | | |
| CTO | | | |

---

**Version**: 1.0
**Last Updated**: 2026-02-27
**Next Review**: 2026-03-27
