# Scenario Verification Sheet

| Scenario ID | Executed | Screenshot filename | Log/Pytest evidence |
|---|---|---|---|
| P01 | Yes | Swagger_Screenshots/Positive/P01_Register.png | logs/application.log: New user registered |
| P02 | Yes | Swagger_Screenshots/Positive/P02_Login.png | logs/application.log: Login successful |
| P03 | Yes | Swagger_Screenshots/Positive/P03_UserDashboard.png | logs/application.log: User dashboard/Profile accessed |
| P04 | Yes | Swagger_Screenshots/Positive/P04_CreateTicket.png | logs/application.log: Ticket created |
| P05 | Yes | Swagger_Screenshots/Positive/P05_ViewOwnTickets.png | logs/application.log: Tickets retrieved |
| P06 | Yes | Swagger_Screenshots/Positive/P06_ViewTicket.png | logs/application.log: Ticket retrieved |
| P07 | Yes | Swagger_Screenshots/Positive/P07_PutTicket.png | logs/application.log: Ticket updated using PUT |
| P08 | Yes | Swagger_Screenshots/Positive/P08_PatchTicket.png | logs/application.log: Ticket updated using PATCH |
| P09 | Yes | Swagger_Screenshots/Positive/P09_DeleteOwnTicket.png | logs/application.log: Ticket deleted |
| P10 | Yes | Swagger_Screenshots/Positive/P10_Logout.png | logs/application.log: Logout successful |
| P11 | Yes | Swagger_Screenshots/Positive/P11_AdminLogin.png | logs/application.log: Login successful |
| P12 | Yes | Swagger_Screenshots/Positive/P12_AdminDashboard.png | logs/application.log: Administrator dashboard accessed |
| P13 | Yes | Swagger_Screenshots/Positive/P13_AdminUsers.png | logs/application.log: Administrator retrieved users |
| P14 | Yes | Swagger_Screenshots/Positive/P14_AdminTickets.png | logs/application.log: Administrator retrieved all tickets |
| P15 | Yes | Swagger_Screenshots/Positive/P15_AdminStatus.png | logs/application.log: Administrator updated ticket |
| P16 | Yes | Swagger_Screenshots/Positive/P16_AdminPriority.png | logs/application.log: Administrator updated ticket |
| P17 | Yes | Swagger_Screenshots/Positive/P17_AdminDelete.png | logs/application.log: Ticket deleted by administrator |
| N01 | Yes | Swagger_Screenshots/Negative/N01_InvalidEmail.png | 422 validation; Pytest and validation log |
| N02 | Yes | Swagger_Screenshots/Negative/N02_DuplicateEmail.png | 409 conflict; Registration failed log |
| N03 | Yes | Swagger_Screenshots/Negative/N03_MissingFields.png | 422 validation; Request validation log |
| N04 | Yes | Swagger_Screenshots/Negative/N04_IncorrectPassword.png | 401 unauthorized; Login failed log |
| N05 | Yes | Swagger_Screenshots/Negative/N05_UnregisteredEmail.png | 401 unauthorized; Login failed log |
| N06 | Yes | Swagger_Screenshots/Negative/N06_DashboardWithoutLogin.png | 401 unauthorized; Unauthorized access log |
| N07 | Yes | Swagger_Screenshots/Negative/N07_NormalUserAdminDashboard.png | 403 forbidden; Forbidden administrator access log |
| N08 | Yes | Swagger_Screenshots/Negative/N08_AnotherUsersTicket.png | 403/404 ownership result; Pytest assertion |
| N09 | Yes | Swagger_Screenshots/Negative/N09_MissingTicketTitle.png | 422 validation; Request validation log |
| N10 | Yes | Swagger_Screenshots/Negative/N10_EmptyDescription.png | 422 validation; Request validation log |
| N11 | Yes | Swagger_Screenshots/Negative/N11_InvalidPriority.png | 422 validation; Request validation log |
| N12 | Yes | Swagger_Screenshots/Negative/N12_NonexistentTicket.png | 404; Ticket not found log |
| N13 | Yes | Swagger_Screenshots/Negative/N13_UpdateNonexistentTicket.png | 404; Ticket not found log |
| N14 | Yes | Swagger_Screenshots/Negative/N14_DeleteNonexistentTicket.png | 404; Ticket not found log |
| N15 | Yes | Swagger_Screenshots/Negative/N15_InvalidUpdateCategory.png | 422 validation; Request validation log |
| N16 | Yes | Swagger_Screenshots/Negative/N16_AccessAfterLogout.png | 401 unauthorized; Unauthorized access log |
| N17 | Yes | Swagger_Screenshots/Negative/N17_NormalUserAdminUpdate.png | 403 forbidden; Forbidden administrator access log |
| N18 | Yes | Swagger_Screenshots/Negative/N18_PublicAdminRegistration.png | Role safely defaults to user; 201/422 evidence |
| E01 | Yes | Swagger_Screenshots/Exceptions/E01_DatabaseFailureTicketCreation.png | Controlled Pytest mock; ERROR log |
| E02 | Yes | Swagger_Screenshots/Exceptions/E02_DatabaseFailureTicketRetrieval.png | Controlled Pytest mock; ERROR log |
| E03 | Yes | Swagger_Screenshots/Exceptions/E03_UnexpectedTicketUpdate.png | Controlled Pytest mock; ERROR log |
| E04 | Yes | Swagger_Screenshots/Exceptions/E04_UnexpectedTicketDeletion.png | Controlled Pytest mock; ERROR log |
| E05 | Yes | Swagger_Screenshots/Exceptions/E05_MockedDependencyException.png | MagicMock exception assertion |
| E06 | Yes | Swagger_Screenshots/Exceptions/E06_DatabaseDependencyFailure.png | Dependency override exception assertion |

## Test evidence

- Full 41-scenario run: `Pytest_Results/41_scenarios_results.txt`
- 41-scenario execution screenshot: `Pytest_Results/41_scenarios_execution.png`
- Scenario source: `tests/test_all_41_scenarios.py`
- MagicMock source: `tests/test_mocking.py`
- Complete application log: `logs/application.log`
