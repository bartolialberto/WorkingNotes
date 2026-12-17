# TLS and HTTPS

- [SSL/TLS and PKI History](https://www.feistyduck.com/ssl-tls-and-pki-history/)
A comprehensive history of the most important events that shaped the SSL/TLS and PKI ecosystem (i.e., certificates and certification authorities). Describes the major vulnerabilities discovered in this area. 
- [SSL Server Test](https://www.ssllabs.com/ssltest/index.html) Free online service performs a deep analysis of the configuration of any TLS SSL web server on the public Internet (is the TLS configuration ofn esse3.units.it ok?)
- [Security Headers](https://securityheaders.com/) A similar service that focusses instead on the security-relevant HTTPS headers.

## TLS internals

- [31 TLS](https://textbook.cs161.org/network/tls.html) from Computer Security at Berkeley (CS161). Everything in this book is more than ok. 
- [The Illustrated TLS 1.2 Connection](https://tls12.xargs.org/)
Every byte explained and reproduced (TLS 1.2, TLS 1.3, QUIC)
- [The First Few Milliseconds of an TLS 1.2 Connection](https://tlseminar.github.io/first-few-milliseconds/) 
- [Why use TLS 1.3?](https://www.cloudflare.com/learning/ssl/why-use-tls-1.3/) by Cloudflare, clear and concise.

## Certification authorities: trust and revocation

- [13. Certificates](https://textbook.cs161.org/crypto/certificates.html) from Computer Security at Berkeley (CS161). Everything in this book is more than ok. 
- [What’s going on with certificate revocation?](https://blog.apnic.net/2022/03/22/whats-going-on-with-certificate-revocation/) A *fantastic* description of why certificate revocation is so hard. Complex because the topic is complex.
- [Delegating trust is really, really, really hard (infosec edition)](https://pluralistic.net/2022/11/09/infosec-blackpill/) A *fantastic* description of why defining and managing trust in certification authorities is so hard. Complex because the topic is complex.
- [Russia’s certificate authority for sanctioned organizations](https://koen.engineer/russias-certificate-authority-for-sanctioned-organizations-645d61af8ac6)
- [The Difference Between Root Certificate Authorities, Intermediates, and Resellers](https://www.agwa.name/blog/post/roots_intermediates_and_resellers)
- [Checking if a Certificate is Revoked: How Hard Can It Be?](https://www.agwa.name/blog/post/checking_if_a_certificate_is_revoked_how_hard_can_it_be) Another discussion of why certificate revocation is hard. 

## Certificate Transparency

- [Certificate Transparency Logs —What you need to know](https://medium.com/cloud-security/certificate-transparency-logs-what-you-need-to-know-c7d20738eaa9#id_token=eyJhbGciOiJSUzI1NiIsImtpZCI6IjY3NmRhOWQzMTJjMzlhNDI5OTMyZjU0M2U2YzFiNmU2NTEyZTQ5ODMiLCJ0eXAiOiJKV1QifQ.eyJpc3MiOiJodHRwczovL2FjY291bnRzLmdvb2dsZS5jb20iLCJuYmYiOjE2ODkyNDE1MDMsImF1ZCI6IjIxNjI5NjAzNTgzNC1rMWs2cWUwNjBzMnRwMmEyamFtNGxqZGNtczAwc3R0Zy5hcHBzLmdvb2dsZXVzZXJjb250ZW50LmNvbSIsInN1YiI6IjEwODUxNDk3MzE5Nzc1ODMxMTMyMiIsImVtYWlsIjoiYmFydG9saS5hbGJlcnRvQGdtYWlsLmNvbSIsImVtYWlsX3ZlcmlmaWVkIjp0cnVlLCJhenAiOiIyMTYyOTYwMzU4MzQtazFrNnFlMDYwczJ0cDJhMmphbTRsamRjbXMwMHN0dGcuYXBwcy5nb29nbGV1c2VyY29udGVudC5jb20iLCJuYW1lIjoiQWxiZXJ0byBCYXJ0b2xpIiwicGljdHVyZSI6Imh0dHBzOi8vbGgzLmdvb2dsZXVzZXJjb250ZW50LmNvbS9hL0FBY0hUdGVnUzdLU2h0UTRHcVpETmg3bDk5NngtQnVSUTJvNTNxckI3Vjl1TWtSM0RoYz1zOTYtYyIsImdpdmVuX25hbWUiOiJBbGJlcnRvIiwiZmFtaWx5X25hbWUiOiJCYXJ0b2xpIiwiaWF0IjoxNjg5MjQxODAzLCJleHAiOjE2ODkyNDU0MDMsImp0aSI6IjM2NDk4Y2I0MThkNTI3OGI4NjU4Njk4NTk1YjQ5MTFlNmFlOTdmYWYifQ.OJSvpq_4YeJAyH5Eh9W4zW4e1jA2Jy8eMCWEO5n09zK3nDGQfc4b5E6ccWkxsClQVimZg-Yn8y2lg_i82X5JBsrQSGnWlePDDptQDhUClP9o59aJOOUwQ1wl3SMrHBWTYhTcQ0_YKGdL9CNg9ekRv0GN5I0nDvwaHa-3P8-QN2KzURlPOK32R_w2Q-ASVaWvp3rzLjbvd1Sh2d6xe7xRB34TQtlFrbS1lOjMD9RQG9aOGg5zJRr-qyLO1S3TnXExykFdPxoH-wGmpqcyathexI9t1MB-7wUn1rjQcPx_GRF8u1B6ePTQIS5_FWPZ466q5868XHTvqHodHbCMJufxDA)

## Certificate pinning

- [Understanding certificate pinning](https://littlemaninmyhead.wordpress.com/2020/06/08/understanding-certificate-pinning/)
- [Certificate pinning: A Comparative Analysis of Certificate Pinning in Android & iOS](https://repositum.tuwien.at/bitstream/20.500.12708/150264/1/Pradeep-2022-A%20Comparative%20Analysis%20of%20Certificate%20Pinning%20in%20Android%20%20iOS-ao.pdf). A scientific paper with a large scale analysis. Interesting for understanding how to determine whether a smartphone app indeed implements Certificate pinning. *"We find that 0.9% to 8% of Android apps and 2.5% to 11% of iOS apps use certificate pinning"*.
- [Intercepting Android App Traffic with BurpSuite](https://www.youtube.com/watch?v=xp8ufidc514) Video on setting up an Android VM, Installing the Burp Certificate in the System Store, and proxying application traffic through BurpSuite. It also go over using Frida to defeat certificate pinning.
- [Easy Way to Bypass SSL Pinning with Objection & Frida (Beginner Friendly)](https://petruknisme.medium.com/easy-way-to-bypass-ssl-pinning-with-objection-frida-beginner-friendly-58118be4094)

## Proxy TLS interception
 
- [Encrypted Traffic Analysis (ENISA)](https://www.enisa.europa.eu/publications/encrypted-traffic-analysis) Key use cases: application identification, network analytics, user information identification, detection of encrypted malware, file/device/website/location fingerprinting and DNS tunnelling detection.
- [Understanding MITM Proxies with HTTPS](Understanding_MITM_proxies_with_HTTPS.md) In this web site.

### Software tools

- [mitmproxy](https://mitmproxy.org/) is your swiss-army knife for debugging, testing, privacy measurements, and penetration testing. It can be used to intercept, inspect, modify and replay web traffic such as HTTP/1, HTTP/2, WebSockets, or any other SSL/TLS-protected protocols
- [Burp Suite Community Edition](https://portswigger.net/burp/communitydownload) Start your web security testing journey for free.
- [Fiddler](https://www.telerik.com/fiddler) Web debugging proxy for MacOS, Windows, and Linux

### Evilginx

- [Evilginx 3.0](https://github.com/kgretzky/evilginx2) Man-in-the-middle attack framework used for phishing login credentials along with session cookies, which in turn allows to bypass 2-factor authentication protection.
    - This tool is a successor to Evilginx, released in 2017, which used a custom version of nginx HTTP server to provide man-in-the-middle functionality to act as a proxy between a browser and phished website.
    - Most existing tutorials are for version 2. Version 3 phishlets (i.e., YAML configuration files for targeting a specific site) are not fully compatible with version 2, hence some tutorial might not work with the new version.
- [Bypassing 2FA Authentication with Evilginx2](https://www.trustwave.com/en-us/resources/blogs/spiderlabs-blog/bypassing-2fa-authentication-with-evilginx2/)
- [How to set up Evilginx to phish Office 365 credentials](https://janbakker.tech/how-to-set-up-evilginx-to-phish-office-365-credentials/)