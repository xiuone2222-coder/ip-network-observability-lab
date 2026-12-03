*** Settings ***
Library    ${CURDIR}/http_probe.py

*** Variables ***
${BASE_URL}    http://127.0.0.1:19086
${EXPECTED}    integration-gitops-v2

*** Test Cases ***
Web Workload Returns The Git Revision Message
    ${body}=    Read Page    ${BASE_URL}
    Should Be Equal    ${body}    ${EXPECTED}

Web Workload Rejects A Missing Resource
    ${status}=    Read Status    ${BASE_URL}/integration-missing-resource
    Should Be Equal As Integers    ${status}    404
