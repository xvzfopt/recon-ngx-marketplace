# =====================================================================================
# Imports: External
# =====================================================================================
import os
import shutil

# =====================================================================================
# Imports: Internal
# =====================================================================================
from recon.sdk.exceptions import *
from module_test_case import ModuleTestCase

# =====================================================================================
# Companies House Explorer Module Test Case
# =====================================================================================
class TestCompaniesHouseExplorer(ModuleTestCase):
    '''
    Tests the Companies House Explorer Module
    '''

    # =====================================================================================
    # Properties
    # =====================================================================================
    VERBOSITY = 1
    FQN = "discovery/companies/companies_house_explorer"
    TEST_RESULTS_OFFICER_APPOINTMENTS   = "test_results_officer_appointments.json"
    TEST_RESULTS_OFFICERS_SEARCH        = "test_results_officers_search.json"
    TEST_RESULTS_COMPANY_SEARCH         = "test_results_company_search.json"
    TEST_RESULTS_ADDRESS_LOOKUP         = "test_results_address_lookup.json"
    TEST_RESULTS_COMPANY_OFFICERS       = "test_results_company_officers.json"
    TEST_RESULTS_COMPANY_DOCS_LISTING   = "test_results_company_docs_listing.json"
    TEST_RESULTS_COMPANY_PROFILE        = "test_results_company_profile.json"
    TEST_FILING_ITEM                    = "test_filing_item.json"
    TEST_FILE_METADATA                  = "test_file_metadata.json"

    TEST_OFFICER                = "Christopher Jon Taylor"
    TEST_COMPANY                = "Tesco Plc"
    TEST_COMPANY_NUMBER         = "00445790"
    TEST_DOC_ID                 = "MzU1NDcxNzgwOGFkaXF6a2N4"
    TEST_DOWNLOAD_FILE          = "test_file_download.pdf"
    TEST_DOWNLOAD_DEST_FILENAME = "%s_ap01_2026-11-09" % TEST_COMPANY_NUMBER

    # =====================================================================================
    # General Methods
    # =====================================================================================
    def setUp(self):
        super().setUp()

        # Set up Recon-NGX App
        self.set_up_recon_ngx()

        # Build Modules Paths
        mod_file_path = os.path.join(self.MODULES_PATH, self.FQN)

        # Load Module
        self._module = self.load_module(self.FQN, mod_file_path)

        # Test Results Files
        self.test_results_officers_search = os.path.join(os.path.dirname(__file__), self.TEST_RESULTS_OFFICERS_SEARCH)
        self.test_results_officer_appointments = os.path.join(os.path.dirname(__file__), self.TEST_RESULTS_OFFICER_APPOINTMENTS)

        self.test_results_company_search = os.path.join(os.path.dirname(__file__), self.TEST_RESULTS_COMPANY_SEARCH)
        self.test_results_address_lookup = os.path.join(os.path.dirname(__file__), self.TEST_RESULTS_ADDRESS_LOOKUP)
        self.test_results_company_officers = os.path.join(os.path.dirname(__file__), self.TEST_RESULTS_COMPANY_OFFICERS)
        self.test_results_company_docs_listing = os.path.join(os.path.dirname(__file__), self.TEST_RESULTS_COMPANY_DOCS_LISTING)
        self.test_results_company_profile = os.path.join(os.path.dirname(__file__), self.TEST_RESULTS_COMPANY_PROFILE)
        self.test_filing_item = os.path.join(os.path.dirname(__file__), self.TEST_FILING_ITEM)
        self.test_file_metadata = os.path.join(os.path.dirname(__file__), self.TEST_FILE_METADATA)
        self.test_file_download_path = os.path.join(os.path.dirname(__file__), self.TEST_DOWNLOAD_FILE)

    # =====================================================================================
    # Unit tests
    # =====================================================================================
    def test_do_officer(self):
        '''
        Tests command execution: officer
        '''
        # Set options
        self._recon.set_verbosity(2)

        # Execute Module
        self._recon.validate_options(self._module)
        self._module.preflight()
        self._module.do_officer("")

        # =====================================================================================
        # Check output
        # =====================================================================================
        self.assertInOutput("Executes officer commands")
        self.assertInOutput(r"Usage: officer <search> \[...\]")

    def test_do_officer_search(self):
        '''
        Tests command execution: officer search
        '''

        # Set options
        self._recon.set_verbosity(2)
        self._recon.validate_options(self._module)

        # Run Module Prep
        self._module.preflight()
        self._module.module_pre()
        self._module._set_up_parsers()

        # Set Test Files
        self._module._test_results_officers_search = self.test_results_officers_search
        self._module._test_results_officer_appointments = self.test_results_officer_appointments

        # Run Officer search
        self._module.do_officer("search '%s'" % self.TEST_OFFICER, True)

        # =====================================================================================
        # Check output
        # =====================================================================================
        self.assertInOutput(".*Loading officer search results from file")
        self.assertInOutput(".*Loading officer appointments data from file")

        # Check Officer Data
        self.assertInOutput(r".*\[\+\] Christopher Jon TAYLOR")
        self.assertInOutput(".*Total Appointments: 1")
        self.assertInOutput(".*Address line 1: Tesco House, Shire Park")
        self.assertInOutput(".*Address line 2: Kestrel Way")
        self.assertInOutput(".*Country: United Kingdom")
        self.assertInOutput(".*Locality: Welwyn Garden City")
        self.assertInOutput(".*Postal code: AL7 1GA")

        # Check Officer Appointment
        self.assertInOutput(".*TESCO STORES LIMITED")
        self.assertInOutput(".*Role: Secretary")
        self.assertInOutput(".*Company Status: Active")
        self.assertInOutput(".*Appointed On: 2025-04-14")

        self.assertInOutput(".*Total Results: 10")

    def test_do_company(self):
        '''
        Tests command execution: company
        '''
        # Set options
        self._recon.set_verbosity(2)

        # Execute Module
        self._recon.validate_options(self._module)
        self._module.preflight()
        self._module.do_company("")

        # =====================================================================================
        # Check output
        # =====================================================================================
        self.assertInOutput("Executes company commands")
        self.assertInOutput(
            r"Usage: company <find-address|find-number|get-document|list-documents|list-officers"
            r"|search> \[...\]"
        )

    def test_do_company_find_number(self):
        '''
        Tests command execution: find-number
        '''

        # Set options
        self._recon.set_verbosity(2)
        self._recon.validate_options(self._module)

        # Run Module Prep
        self._module.preflight()
        self._module.module_pre()
        self._module._set_up_parsers()

        # Set Test Files
        self._module._test_results_company_search = self.test_results_company_search

        # Run find-number
        self._module.do_company("find-number '%s'" % self.TEST_COMPANY, True)

        # =====================================================================================
        # Check output
        # =====================================================================================
        self.assertInOutput(".*Loading companies search results from file")

        self.assertInOutput(".*TESCO PLC")
        self.assertInOutput(".*00445790")

    def test_do_company_find_address(self):
        '''
        Tess command execution: company find-address
        '''

        # Set options
        self._recon.set_verbosity(2)
        self._recon.validate_options(self._module)

        # Run Module Prep
        self._module.preflight()
        self._module.module_pre()
        self._module._set_up_parsers()

        # Set Test Files
        self._module._test_results_address_lookup = self.test_results_address_lookup

        # Run find-address
        self._module.do_company("find-address '%s'" % self.TEST_COMPANY_NUMBER, True)

        # =====================================================================================
        # Check output
        # =====================================================================================
        self.assertInOutput(".*Loading company address results from file")
        self.assertInOutput(".*Company %s - Address" % self.TEST_COMPANY_NUMBER)
        self.assertInOutput(".*Etag: b0711fe6fc8e9936a50a1e14e40ef9367f46bbf6")
        self.assertInOutput(".*Kind: registered-office-address")
        self.assertInOutput(".*Address line 1: Tesco House, Shire Park")
        self.assertInOutput(".*Address line 2: Kestrel Way")
        self.assertInOutput(".*Country: United Kingdom")
        self.assertInOutput(".*Locality: Welwyn Garden City")
        self.assertInOutput(".*Postal code: AL7 1GA")

    def test_do_company_get_profile(self):
        '''
        Tess command execution: company get-profile
        '''

        # Set options
        self._recon.set_verbosity(2)
        self._recon.validate_options(self._module)

        # Run Module Prep
        self._module.preflight()
        self._module.module_pre()
        self._module._set_up_parsers()

        # Set Test Files
        self._module._test_results_company_profile = self.test_results_company_profile

        # Run find-address
        self._module.do_company("get-profile '%s'" % self.TEST_COMPANY_NUMBER, True)

        # =====================================================================================
        # Check output
        # =====================================================================================
        self.assertInOutput(".*Loading company profile data from file")
        self.assertInOutput(".*TESCO PLC")
        self.assertInOutput(".*Company Number: %s" % self.TEST_COMPANY_NUMBER)
        self.assertInOutput(".*Company Type: plc")
        self.assertInOutput(".*Date of Creation: 1947-11-27")
        self.assertInOutput(".*Can File: True")
        self.assertInOutput(".*Has Been Liquidated: False")
        self.assertInOutput(".*Has Insolvency History: False")
        self.assertInOutput(".*Jurisdiction: england-wales")

        self.assertInOutput(".*ADDRESS")
        self.assertInOutput(".*Address line 1: Tesco House, Shire Park")
        self.assertInOutput(".*Address line 2: Kestrel Way")
        self.assertInOutput(".*Country: United Kingdom")
        self.assertInOutput(".*Locality: Welwyn Garden City")
        self.assertInOutput(".*Postal code: AL7 1GA")

        self.assertInOutput(".*PREVIOUS NAMES")
        self.assertInOutput(r".*TESCO STORES \(HOLDINGS\) PUBLIC LIMITED COMPANY")
        self.assertInOutput(r".*TESCO STORES \(HOLDINGS\) LIMITED")

        self.assertInOutput(".*LAST ACCOUNTS")
        self.assertInOutput(".*Made up to: 2026-02-28")
        self.assertInOutput(".*Period end on: 2026-02-28")
        self.assertInOutput(".*Period start on: 2025-02-27")

        self.assertInOutput(".*NEXT ACCOUNTS")
        self.assertInOutput(".*Due on: 2027-08-26")
        self.assertInOutput(".*Overdue: False")
        self.assertInOutput(".*Period end on: 2027-02-26")
        self.assertInOutput(".*Period start on: 2026-03-01")

        self.assertInOutput(".*CONFIRMATION STATEMENT")
        self.assertInOutput(".*Last made up to: 2026-06-18")
        self.assertInOutput(".*Next due: 2027-07-02")
        self.assertInOutput(".*Next made up to: 2027-06-18")
        self.assertInOutput(".*Overdue: False")

    def test_do_company_list_officers(self):
        '''
        Tess command execution: company list-officers
        '''

        # Set options
        self._recon.set_verbosity(2)
        self._recon.validate_options(self._module)

        # Run Module Prep
        self._module.preflight()
        self._module.module_pre()
        self._module._set_up_parsers()

        # Set Test Files
        self._module._test_results_company_officers = self.test_results_company_officers

        # Run find-address
        self._module.do_company("list-officers '%s'" % self.TEST_COMPANY_NUMBER, True)

        # =====================================================================================
        # Check output
        # =====================================================================================
        self.assertInOutput(".*Loading company officers results from file")

        self.assertInOutput(".*Secretary - TAYLOR, Christopher Jon")
        self.assertInOutput(".*ID: 334718260001")
        self.assertInOutput(".*Status: Active")
        self.assertInOutput(".*Appointed On: 2025-04-14")
        self.assertInOutput(".*Address line 1: Shire Park")
        self.assertInOutput(".*Address line 2: Kestrel Way")
        self.assertInOutput(".*Country: United Kingdom")
        self.assertInOutput(".*Locality: Welwyn Garden City")
        self.assertInOutput(".*Postal code: AL7 1GA")
        self.assertInOutput(".*Premises: Tesco House")

        self.assertInOutput(".*Total results: 10")

    def test_do_company_list_documents(self):
        '''
        Test command execution: company list-document
        '''

        # Set options
        self._recon.set_verbosity(2)
        self._recon.validate_options(self._module)

        # Run Module Prep
        self._module.preflight()
        self._module.module_pre()
        self._module._set_up_parsers()

        # Set Test Files
        self._module._test_results_company_docs_listing = self.test_results_company_docs_listing

        # Run find-address
        self._module.do_company("list-documents '%s'" % self.TEST_COMPANY_NUMBER, True)

        # =====================================================================================
        # Check output
        # =====================================================================================
        self.assertInOutput(".*Loading company docs results from file")

        self.assertInOutput(r".*\[\*\] Capital Cancellation Shares")
        self.assertInOutput(".*ID: MzU1NzY4MTAxM2FkaXF6a2N4")
        self.assertInOutput(".*Date: 2026-11-24")
        self.assertInOutput(".*Category: capital")
        self.assertInOutput(".*Pages: 4")

        self.assertInOutput(".*Total Available Documents: 8376")

    def test_do_company_get_document(self):
        '''
        Test command execution: company get-document
        '''

        # Clear previous downloads
        download_path = os.path.join(self.TMP_PATH, "companies_house")
        if os.path.isdir(download_path):
            shutil.rmtree(download_path)
        self.assertFalse(os.path.isdir(download_path))

        # Set options
        self._recon.set_verbosity(2)
        self._recon.validate_options(self._module)

        # Run Module Prep
        self._module.preflight()
        self._module.module_pre()
        self._module._set_up_parsers()

        # Set Test Files
        self._module._test_filing_item = self.test_filing_item
        self._module._test_file_metadata = self.test_file_metadata
        self._module._test_file_download_path = self.test_file_download_path

        # Run get-document
        self._module.do_company("get-document '%s' %s --dest='%s'" % (
            self.TEST_COMPANY_NUMBER,
            self.TEST_FILE_METADATA,
            self.TMP_PATH
        ), True)

        # Check output
        self.assertInOutput(".*Loading filing item from file")
        self.assertInOutput(".*Loading document metadata from file")
        self.assertInOutput(".*Loading downloaded file from test path")

        # Check Download
        dest_folder = os.path.join(self.TMP_PATH, "companies_house", self.TEST_COMPANY_NUMBER)
        dest_file = os.path.join(dest_folder, self.TEST_DOWNLOAD_DEST_FILENAME)
        self.assertTrue(os.path.isdir(dest_folder))
        self.assertTrue(os.path.isfile(dest_file))

        # Compare Files
        with open(self.test_file_download_path, "rb") as source_file:
            source_content = source_file.read()

        with open(dest_file, "rb") as dest_file:
            dest_content = dest_file.read()

        self.assertEqual(source_content, dest_content)

    def test_do_company_search(self):
        '''
        Tests command execution: company search
        '''

        # Set options
        self._recon.set_verbosity(2)
        self._recon.validate_options(self._module)

        # Run Module Prep
        self._module.preflight()
        self._module.module_pre()
        self._module._set_up_parsers()

        # Set Test Files
        self._module._test_results_company_search = self.test_results_company_search

        # Run find-address
        self._module.do_company("search '%s'" % self.TEST_COMPANY, True)

        # =====================================================================================
        # Check output
        # =====================================================================================
        self.assertInOutput(".*Loading companies search results from file")

        self.assertInOutput(".* TESCO PLC")
        self.assertInOutput(".* Company Number: %s" % self.TEST_COMPANY_NUMBER)
        self.assertInOutput(".* Type: plc")
        self.assertInOutput(".* Status: Active")
        self.assertInOutput(".* Incorporated On: 1947-11-27")

        self.assertInOutput(".* Address line 1: Kestrel Way")
        self.assertInOutput(".* Country: United Kingdom")
        self.assertInOutput(".* Locality: Welwyn Garden City")
        self.assertInOutput(".* Postal code: AL7 1GA")
        self.assertInOutput(".* Premises: Tesco House, Shire Park")

        self.assertInOutput(r".* TESCO BLUE \(GP\) LIMITED")
        self.assertInOutput(".* Company Number: 05721650")
        self.assertInOutput(".* Type: ltd")
        self.assertInOutput(".* Status: Active")
        self.assertInOutput(".* Incorporated On: 2006-02-24")

        self.assertInOutput(".* Address line 1: Kestrel Way")
        self.assertInOutput(".* Country: United Kingdom")
        self.assertInOutput(".* Locality: Welwyn Garden City")
        self.assertInOutput(".* Postal code: AL7 1GA")
        self.assertInOutput(".* Premises: Tesco House, Shire Park")

        self.assertInOutput(".* Total Results: 10")

    def test_do_officer_failures(self):
        '''
        Tests command execution failures: do officer
        '''

        # Set options
        self._recon.set_verbosity(2)

        # Execute Module
        self._recon.validate_options(self._module)
        self._module.preflight()

        # =====================================================================================
        # Test - Unknown subcommand
        # =====================================================================================
        self._module.do_officer("unknown-command")
        self.assertInOutput("Executes officer commands")
        self.assertInOutput(r"Usage: officer <search> \[...\]")

    def test_do_officer_search_failures(self):
        '''
        Tests command execution failures: do officer search
        '''

        # Set options
        self._recon.set_verbosity(2)

        # Execute Module
        self._recon.validate_options(self._module)
        self._module.preflight()

        # =====================================================================================
        # Test - Bad Result Limit
        # =====================================================================================
        self._module.do_officer("search '%s' --result-limit=blah" % self.TEST_OFFICER)
        self.assertInOutput(".*Argument --result-limit: invalid int value: 'blah'")
        self.assertInOutput(".*See 'officer search -h' for help")

        # =====================================================================================
        # Test - Unknown argument
        # =====================================================================================
        self.clear_console_output()
        self._module.do_officer("search '%s' --hello=blah" % self.TEST_OFFICER)
        self.assertInOutput(".*Unrecognized arguments: --hello=blah")
        self.assertInOutput(".*See 'officer search -h' for help")

        # =====================================================================================
        # Test - No arguments
        # =====================================================================================
        self.clear_console_output()
        self._module.do_officer("search")
        self.assertInOutput(".*Performs an officer search and prints the results")
        self.assertInOutput(".*usage: officer search")

    def test_do_company_failures(self):
        '''
        Tests command execution failures: do company
        '''

        # Set options
        self._recon.set_verbosity(2)

        # Execute Module
        self._recon.validate_options(self._module)
        self._module.preflight()

        # =====================================================================================
        # Test - Unknown subcommand
        # =====================================================================================
        self._module.do_company("unknown-command")
        self.assertInOutput("Executes company commands")
        self.assertInOutput(r"Usage: company <find-address")

    def test_do_company_find_number_failures(self):
        '''
        Tests command execution failures: do company find-number
        '''

        # Set options
        self._recon.set_verbosity(2)

        # Execute Module
        self._recon.validate_options(self._module)
        self._module.preflight()

        # =====================================================================================
        # Test - Bad Result Limit
        # =====================================================================================
        self._module.do_company("find-number '%s' --result-limit=blah" % self.TEST_COMPANY)
        self.assertInOutput(".*Argument --result-limit: invalid int value: 'blah'")
        self.assertInOutput(".*See 'company find-number -h' for help")

        # =====================================================================================
        # Test - Unknown argument
        # =====================================================================================
        self.clear_console_output()
        self._module.do_company("find-number '%s' --hello=blah" % self.TEST_OFFICER)
        self.assertInOutput(".*Unrecognized arguments: --hello=blah")
        self.assertInOutput(".*See 'company find-number -h' for help")

        # =====================================================================================
        # Test - No arguments
        # =====================================================================================
        self.clear_console_output()
        self._module.do_company("find-number")
        self.assertInOutput(".*Finds a company's registered number")
        self.assertInOutput(".*usage: company find-number")

    def test_do_company_find_address_failures(self):
        '''
        Tests command execution failures: do company find-address
        '''

        # Set options
        self._recon.set_verbosity(2)

        # Execute Module
        self._recon.validate_options(self._module)
        self._module.preflight()

        # =====================================================================================
        # Test - Unknown argument
        # =====================================================================================
        self.clear_console_output()
        self._module.do_company("find-address '%s' --hello=blah" % self.TEST_OFFICER)
        self.assertInOutput(".*Unrecognized arguments: --hello=blah")
        self.assertInOutput(".*See 'company find-address -h' for help")

        # =====================================================================================
        # Test - No arguments
        # =====================================================================================
        self.clear_console_output()
        self._module.do_company("find-address")
        self.assertInOutput(".*Finds a company's registered address")
        self.assertInOutput(".*usage: company find-address")

    def test_do_company_get_profile_failures(self):
        '''
        Tests command execution failures: do company get-profile
        '''

        # Set options
        self._recon.set_verbosity(2)

        # Execute Module
        self._recon.validate_options(self._module)
        self._module.preflight()

        # =====================================================================================
        # Test - Unknown argument
        # =====================================================================================
        self.clear_console_output()
        self._module.do_company("get-profile '%s' --hello=blah" % self.TEST_COMPANY)
        self.assertInOutput(".*Unrecognized arguments: --hello=blah")
        self.assertInOutput(".*See 'company get-profile -h' for help")

        # =====================================================================================
        # Test - No arguments
        # =====================================================================================
        self.clear_console_output()
        self._module.do_company("get-profile")
        self.assertInOutput(".*Gets a company's full profile")
        self.assertInOutput(".*usage: company get-profile")

    def test_do_company_list_officers_failures(self):
        '''
        Tests command execution failures: do company list-officers
        '''

        # Set options
        self._recon.set_verbosity(2)

        # Execute Module
        self._recon.validate_options(self._module)
        self._module.preflight()

        # =====================================================================================
        # Test - Bad Result Limit
        # =====================================================================================
        self._module.do_company("list-officers '%s' --result-limit=blah" % self.TEST_COMPANY)
        self.assertInOutput(".*Argument --result-limit: invalid int value: 'blah'")
        self.assertInOutput(".*See 'company list-officers -h' for help")

        # =====================================================================================
        # Test - Unknown argument
        # =====================================================================================
        self.clear_console_output()
        self._module.do_company("list-officers '%s' --hello=blah" % self.TEST_OFFICER)
        self.assertInOutput(".*Unrecognized arguments: --hello=blah")
        self.assertInOutput(".*See 'company list-officers -h' for help")

        # =====================================================================================
        # Test - No arguments
        # =====================================================================================
        self.clear_console_output()
        self._module.do_company("list-officers")
        self.assertInOutput(".*Lists a company's officers")
        self.assertInOutput(".*usage: company list-officers")

    def test_do_company_list_documents_failures(self):
        '''
        Tests command execution failures: do company list-documents
        '''

        # Set options
        self._recon.set_verbosity(2)

        # Execute Module
        self._recon.validate_options(self._module)
        self._module.preflight()

        # =====================================================================================
        # Test - Bad Result Limit
        # =====================================================================================
        self._module.do_company("list-documents '%s' --result-limit=blah" % self.TEST_COMPANY)
        self.assertInOutput(".*Argument --result-limit: invalid int value: 'blah'")
        self.assertInOutput(".*See 'company list-documents -h' for help")

        # =====================================================================================
        # Test - Unknown argument
        # =====================================================================================
        self.clear_console_output()
        self._module.do_company("list-documents '%s' --hello=blah" % self.TEST_OFFICER)
        self.assertInOutput(".*Unrecognized arguments: --hello=blah")
        self.assertInOutput(".*See 'company list-documents -h' for help")

        # =====================================================================================
        # Test - No arguments
        # =====================================================================================
        self.clear_console_output()
        self._module.do_company("list-documents")
        self.assertInOutput(".*Lists a company's documents")
        self.assertInOutput(".*usage: company list-documents")

    def test_do_company_get_document_failures(self):
        '''
        Tests command execution failures: do company get-document
        '''

        # Set options
        self._recon.set_verbosity(2)

        # Execute Module
        self._recon.validate_options(self._module)
        self._module.preflight()
        self._module.module_pre()

        # Set Test Files
        self._module._test_filing_item = self.test_filing_item
        self._module._test_file_metadata = self.test_file_metadata
        self._module._test_file_download_path = self.test_file_download_path

        # =====================================================================================
        # Test - Bad Destinations
        # =====================================================================================
        self._module.do_company("get-document '%s' '%s' --dest=88" % (self.TEST_COMPANY_NUMBER, self.TEST_DOC_ID), True)
        self.assertInOutput(".*Destination path is not a valid directory: 88")

        self.clear_console_output()
        self._module.do_company("get-document '%s' '%s' --dest=/etc/bash.bashrc" % (self.TEST_COMPANY_NUMBER, self.TEST_DOC_ID), True)
        self.assertInOutput(".*Destination path is not a valid directory: /etc/bash.bashrc")

        # =====================================================================================
        # Test - Document ID Missing
        # =====================================================================================
        self.clear_console_output()
        self._module.do_company("get-document '%s'" % self.TEST_COMPANY_NUMBER, True)
        self.assertInOutput(".*The following arguments are required: document_id")
        self.assertInOutput(".*See 'company get-document -h' for help")

        # =====================================================================================
        # Test - Unknown argument
        # =====================================================================================
        self.clear_console_output()
        self._module.do_company("get-document '%s' '%s' --hello=blah" % (self.TEST_COMPANY_NUMBER, self.TEST_DOC_ID), True)
        self.assertInOutput(".*Unrecognized arguments: --hello=blah")
        self.assertInOutput(".*See 'company get-document -h' for help")

        # =====================================================================================
        # Test - No arguments
        # =====================================================================================
        self.clear_console_output()
        self._module.do_company("get-document", True)
        self.assertInOutput(".*Downloads a company document. Requires a valid company number and the document's Transaction ID")
        self.assertInOutput(".*usage: company get-document")

    def test_general_failures(self):
        '''
        Tests general module failures
        '''

        # Set options
        self._recon.set_verbosity(2)

        # Set Up Module
        self._recon.validate_options(self._module)
        self._module.preflight()

        # Set API Key
        km = self._recon.get_key_manager()
        km.add_key("companies_house_api", "my_invalid_key")

        # =====================================================================================
        # Test - Bad Authentication
        # =====================================================================================
        with self.assertRaises(ModuleValidationException) as cm:
            self._module.do_company("list-documents '%s'" % self.TEST_COMPANY_NUMBER, False)
        self.assertExceptionStringEqual("Invalid authentication key. Please check key and try again", cm)

        # =====================================================================================
        # Test - Bad Host
        # =====================================================================================
        self._module.URL_API = self._module.URL_API.replace(".com", "fdsfds33")

        with self.assertRaises(ModuleRuntimeException) as cm:
            self._module.do_company("list-documents '%s'" % self.TEST_COMPANY_NUMBER, False)
        self.assertStartsWith(str(cm.exception), "Unable to reach Companies House API")