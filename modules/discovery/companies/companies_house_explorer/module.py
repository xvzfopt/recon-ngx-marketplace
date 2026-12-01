# =====================================================================================
# Imports: External
# =====================================================================================
import argparse
import shlex
import json
import os
import calendar
from urllib import parse
from recon.sdk import utils
from recon.sdk import CLIParser
from recon.sdk import BaseModule
from recon.sdk.exceptions import ModuleRuntimeException
from recon.sdk.exceptions import ModuleValidationException
from requests.exceptions import RequestException
from requests.exceptions import JSONDecodeError

# =====================================================================================
# Imports: Module Package
# =====================================================================================
from .uk_sic_2007 import UK_SIC_2007

# =====================================================================================
# Module Class: Companies House Explorer
# =====================================================================================
class Module(BaseModule):
    '''
    Companies House Explorer Module
    '''

    # =====================================================================================
    # Module Properties
    # =====================================================================================
    URL_API = "https://api.company-information.service.gov.uk"

    EP_SEARCH           = "/search"
    EP_SEARCH_COMPANIES = EP_SEARCH + "/companies"
    EP_SEARCH_OFFICERS  = EP_SEARCH + "/officers"

    EP_COMPANY          = "/company"
    EP_OFFICERS         = "/officers"
    EP_APPOINTMENTS     = "/appointments"
    EP_FILING_HISTORY   = "/filing-history"
    EP_OFFICE_ADDRESS   = "/registered-office-address"

    EP_DOCUMENT         = "/document/{document_id}/content"

    # =====================================================================================
    # Module Functions
    # =====================================================================================
    def preflight(self):
        '''
        Override: Module prelight
        '''
        self._headers = None

        # Test Result Files - Used for test cases purposes only
        self._test_results_officers_search      = None
        self._test_results_officer_appointments = None

        self._test_results_company_search       = None
        self._test_results_company_profile      = None
        self._test_results_address_lookup       = None
        self._test_results_company_officers     = None
        self._test_results_company_docs_listing = None
        self._test_filing_item                  = None
        self._test_file_metadata                = None
        self._test_file_download_path           = None

        return super().preflight()

    def module_pre(self):
        '''
        Override: Set up module properties and perform any additional validation
        '''

        # Process Keys
        self._api_key = self.get_key("companies_house_api")

        # Set up custom command parsers
        self._set_up_parsers()

    def module_welcome(self):
        '''
        Companies House - Module Welcome
        '''
        # Print Welcome Banner
        banner_path = os.path.join(self.get_package_path(), "banner.txt")
        if os.path.isfile(banner_path):
            with open(banner_path, "r") as banner_file:
                self.write(banner_file.read())

    # =====================================================================================
    # Commands: officer
    # =====================================================================================
    def do_officer(self, params, skip_prep=False):
        '''Executes officer commands'''

        # Check subcommand specified
        if not params:
            self.help_officer()
            return

        # Process subcommands
        command, params = self._parse_command(params)
        if command in self._get_subcommands('officer'):
            return getattr(self, '_do_officer_' + command)(params, skip_prep)
        self.help_officer()

    def _do_officer_search(self, params, skip_prep=False):
        '''Performs an officer search and prints the results'''
        # Prep module
        if not skip_prep:
            self.preflight()
            self.module_pre()

        # Check params
        if not params:
            self._help_officer_search()
            return

        # =====================================================================================
        # Process Arguments
        # =====================================================================================
        try:
            args = self._parser_officer_search.parse_args(shlex.split(params))
            if not args:
                return  # -h/--help
        except argparse.ArgumentError as e:
            self.error(str(e))
            self.error("See 'officer search -h' for help'")
            return

        # =====================================================================================
        # Execute Search
        # =====================================================================================
        results = self._search_officers(args.query, result_limit=args.result_limit, exact_match=args.exact_match)
        if not results:
            self.output("Search yielded no results")
            return

        # =====================================================================================
        # Process Results
        # =====================================================================================
        # Print Raw Data
        if args.raw:
            self.json_print(results)
            return

        # Print Officer Data
        for result in results:
            appointment_count = result.get("appointment_count", 0)

            # Print Basic Info
            self.heading(f"[+] {result['title']}")
            self.write(f"Total Appointments: {appointment_count}", 2)

            # Print DOB Info
            if "date_of_birth" in result:
                self.write(
                    f"DOB: {calendar.month_name[result['date_of_birth']['month']]}, "
                    f"{result['date_of_birth']['year']}",
                    2
                )

            # Print Address
            if "address" in result:
                self.empty_line()
                for field, value in result["address"].items():
                    self.write(f"{field.replace('_', ' ').capitalize()}: {value}", 2)

            # =====================================================================================
            # Fetch and Print Officer appointments
            # =====================================================================================
            appointments_ep = None
            for link_type in result["links"]:
                link = result["links"][link_type]
                if link.endswith(self.EP_APPOINTMENTS):
                    appointments_ep = link
                    break

            if appointments_ep:
                self.empty_line()

                # Fetch Appointments data
                url = f"{self.URL_API}{appointments_ep}"
                if self._test_results_officer_appointments:
                    self.debug("Loading officer appointments data from file")
                    with open(self._test_results_officer_appointments, "r") as results_file:
                        appointments_data = json.load(results_file)
                else:
                    appointments_data = self._api_request("GET", url)

                # Iterate Appointments
                for appointment in appointments_data["items"]:

                    # Extract Company Status
                    company_status = "unknown"
                    if "company_status" in appointment["appointed_to"]:
                        company_status = appointment["appointed_to"]["company_status"]

                    # Check if Officer is Active
                    appointment_active = False
                    if "resigned_on" not in appointments_data and company_status == "active":
                        appointment_active = True
                    status_indicator = self._build_status_indicator(appointment_active)

                    # Print Appointment Information
                    self.heading(f"{status_indicator} {appointment['appointed_to']['company_name']}", 2)
                    self.write(f"Role: {appointment['officer_role'].capitalize()}", 2)
                    self.write(f"Company Status: {company_status.capitalize()}", 2)
                    self.write(f"Company Number: {appointment['appointed_to']['company_number']}", 2)
                    self.write(f"Appointed On: {appointment['appointed_on']}", 2)

        self.empty_line()
        self.output("Total Results: %s" % len(results))

    # =====================================================================================
    # Commands: company
    # =====================================================================================
    def do_company(self, params, skip_prep=False):
        '''Executes company commands'''

        # Check subcommand specified
        if not params:
            self.help_company()
            return

        # Process subcommands
        command, params = self._parse_command(params)
        if command in self._get_subcommands('company'):
            return getattr(self, '_do_company_' + command.replace("-", "__"))(params, skip_prep)
        self.help_company()

    def _do_company_find__number(self, params, skip_prep=False):
        '''Finds a company's registered number'''
        # Prep module
        if not skip_prep:
            self.preflight()
            self.module_pre()

        # =====================================================================================
        # Process Arguments
        # =====================================================================================
        # Check params
        if not params:
            self._help_company_find_number()
            return

        try:
            args = self._parser_company_find_number.parse_args(shlex.split(params))
            if not args:
                return  # -h/--help
        except argparse.ArgumentError as e:
            self.error(str(e))
            self.error("See 'company find-number -h' for help'")
            return

        # =====================================================================================
        # Execute Search
        # =====================================================================================
        results = self._search_companies(args.query, result_limit=args.result_limit, exact_match=args.exact_match)
        if not results:
            self.output("Search yielded no results")
            return

        # Process Results
        for result in results:
            self.heading(result["title"])
            self.write(result["company_number"], 2)
        self.empty_line()

    def _do_company_find__address(self, params, skip_prep=False):
        '''Finds a company's registered address'''
        # Prep module
        if not skip_prep:
            self.preflight()
            self.module_pre()

        # =====================================================================================
        # Process Arguments
        # =====================================================================================
        # Check params
        if not params:
            self._help_company_find_address()
            return

        try:
            args = self._parser_company_find_address.parse_args(shlex.split(params))
            if not args:
                return  # -h/--help
        except argparse.ArgumentError as e:
            self.error(str(e))
            self.error("See 'company find-address -h' for help'")
            return

        # =====================================================================================
        # Execute Search
        # =====================================================================================
        address_data = self._get_company_address(args.company_number)
        if not address_data:
            self.error("No match for specified company number")
            return

        # =====================================================================================
        # Process Results
        # =====================================================================================
        if args.raw:
            self.json_print(address_data)
        else:
            filtered_fields = ["links"]
            self.heading(f"Company {args.company_number} - Address")
            for field, value in address_data.items():
                if field in filtered_fields:
                    continue
                self.write(f"{field.replace('_', ' ').capitalize()}: {value}", 2)
            self.empty_line()

    def _do_company_get__profile(self, params, skip_prep=False):
        '''Gets a company's full profile'''
        # Prep module
        if not skip_prep:
            self.preflight()
            self.module_pre()

        # =====================================================================================
        # Process Arguments
        # =====================================================================================
        # Check params
        if not params:
            self._help_company_get_profile()
            return

        try:
            args = self._parser_company_get_profile.parse_args(shlex.split(params))
            if not args:
                return  # -h/--help
        except argparse.ArgumentError as e:
            self.error(str(e))
            self.error("See 'company get-profile -h' for help'")
            return

        # =====================================================================================
        # Execute Search
        # =====================================================================================
        profile = self._get_company_profile(args.company_number)
        if not profile:
            self.error("No match for specified company number")
            return

        # =====================================================================================
        # Process Results - Raw
        # =====================================================================================
        # Print Raw Results
        if args.raw:
            self.json_print(profile)
            return

        # =====================================================================================
        # Process Results - Formatted
        # =====================================================================================
        # Process company status
        company_status = profile.get("company_status", "unknown")
        is_active = True if company_status == "active" else False
        status_indicator = self._build_status_indicator(is_active)

        # General Info
        self.heading(f"{status_indicator} {profile['company_name']}")
        self.write(f"Company Number: {profile['company_number']}", 1)
        self.write(f"Company Type: {profile['type']}", 1)
        self.write(f"Date of Creation: {profile['date_of_creation']}", 1)
        if "date_of_cessation" in profile:
            self.write(f"Date of Cessation: {profile['date_of_cessation']}", 1)
        self.write(f"Can File: {profile['can_file']}", 1)
        if "has_been_liquidated" in profile:
            self.write(f"Has Been Liquidated: {profile['has_been_liquidated']}", 1)
        if "has_insolvency_history" in profile:
            self.write(f"Has Insolvency History: {profile['has_insolvency_history']}", 1)
        if "jurisdiction" in profile:
            self.write(f"Jurisdiction: {profile['jurisdiction']}", 1)

        # Business Activities
        if "sic_codes" in profile:
            self.heading(f"BUSINESS ACTIVITIES", 2)
            for sic_code in profile["sic_codes"]:
                self.write(f"* {UK_SIC_2007.get(sic_code, 'Unknown activity')}", 3)

        # Address
        if "registered_office_address" in profile:
            self.heading("ADDRESS", 2)
            address = profile["registered_office_address"]

            for field, value in address.items():
                field = field.replace('_', ' ').capitalize()
                self.write(f"{field}: {value}", 3)

        # Previous Names
        if "previous_company_names" in profile:
            self.heading("PREVIOUS NAMES", 2)
            prev_name_entries = profile["previous_company_names"]

            for prev_name_entry in prev_name_entries:
                self.write(f" * {prev_name_entry['name']}", 3)

        # Accounts
        if "accounts" in profile:
            # Last Accounts
            if "last_accounts" in profile["accounts"]:
                self.heading("LAST ACCOUNTS", 2)
                last_accounts = profile["accounts"]["last_accounts"]

                for field, value in last_accounts.items():
                    field = field.replace('_', ' ').capitalize()
                    self.write(f"{field}: {value}", 3)

            # Next Accounts
            if "next_accounts" in profile["accounts"]:
                self.heading("NEXT ACCOUNTS", 2)
                next_accounts = profile["accounts"]["next_accounts"]

                for field, value in next_accounts.items():
                    field = field.replace('_', ' ').capitalize()
                    self.write(f"{field}: {value}", 3)

        # Annual Return
        if "annual_return" in profile:
            self.heading("ANNUAL RETURN", 2)
            annual_return = profile["annual_return"]

            for field, value in annual_return.items():
                field = field.replace('_', ' ').capitalize()
                self.write(f"{field}: {value}", 3)

        # Confirmation Statement
        if "confirmation_statement" in profile:
            self.heading("CONFIRMATION STATEMENT", 2)
            cs = profile["confirmation_statement"]

            for field, value in cs.items():
                field = field.replace('_', ' ').capitalize()
                self.write(f"{field}: {value}", 3)

        self.empty_line()

    def _do_company_list__officers(self, params, skip_prep=False):
        '''Lists a company's officers'''
        # Prep module
        if not skip_prep:
            self.preflight()
            self.module_pre()

        # =====================================================================================
        # Process Arguments
        # =====================================================================================
        # Check params
        if not params:
            self._help_company_list_officers()
            return

        try:
            args = self._parser_company_list_officers.parse_args(shlex.split(params))
            if not args:
                return  # -h/--help
        except argparse.ArgumentError as e:
            self.error(str(e))
            self.error("See 'company list-officers -h' for help'")
            return

        # =====================================================================================
        # Execute Search
        # =====================================================================================
        results = self._fetch_company_officers(args.company_number, args.result_limit)
        if not results:
            self.error("No match for specified company number")
            return

        # =====================================================================================
        # Process Results
        # =====================================================================================
        officers = []
        for result in results:
            if args.active_only and "resigned_on" in result:
                continue
            officers.append(result)

        # Print Raw Results
        if args.raw:
            self.json_print(officers)
            return

        # Print Formatted results
        for officer in officers:
            is_active = False if "resigned_on" in officer else True
            status_indicator = self._build_status_indicator(is_active)

            # Print standard fields
            self.heading(f"{status_indicator} {officer['officer_role'].capitalize()} - {officer['name']}")
            self.write(f"ID: {officer['person_number']}", 2)
            self.write(f"Status: {'Active' if is_active else 'Resigned'}", 2)

            # Print conditional fields
            if "appointed_on" in officer:
                self.write(f"Appointed On: {officer['appointed_on']}", 2)
            if not is_active:
                self.write(f"Resigned On: {officer['resigned_on']}", 2)
            if "nationality" in officer:
                self.write(f"Nationality: {officer['nationality']}", 2)
            if "country_of_residence" in officer:
                self.write(f"Country of Residence: {officer['country_of_residence']}", 2)
            if "date_of_birth" in officer:
                self.write(
                    f"DOB: {calendar.month_name[officer['date_of_birth']['month']]}, "
                    f"{officer['date_of_birth']['year']}",
                    2
                )

            # Print address information
            if "address" in officer:
                self.empty_line()
                for field, value in result["address"].items():
                    self.write(f"{field.replace('_', ' ').capitalize()}: {value}", 2)

        self.empty_line()
        self.output("Total results: %s" % len(officers))

    def _do_company_list__documents(self, params, skip_prep=False):
        '''Lists a company's documents'''
        # Prep module
        if not skip_prep:
            self.preflight()
            self.module_pre()

        # =====================================================================================
        # Process Arguments
        # =====================================================================================
        # Check params
        if not params:
            self._help_company_list_documents()
            return

        try:
            args = self._parser_company_list_documents.parse_args(shlex.split(params))
        except argparse.ArgumentError as e:
            self.error(str(e))
            self.error("See 'company list-documents -h' for help'")
            return
        if not args:
            return
        self.debug("company list-documents args: %s" % args)

        # =====================================================================================
        # Execute Search
        # =====================================================================================
        results = self._get_company_filings(args.company_number, args.result_limit)
        if not results:
            self.error("No match for specified company number")
            return

        # =====================================================================================
        # Process Results
        # =====================================================================================
        if args.raw:
            self.json_print(results)
            return

        for item in results["items"]:
            self.heading(f"[*] {item['description'].replace('-', ' ').title()}")
            self.write("ID: " + item["transaction_id"], 2)
            self.write("Date: " + item["date"], 2)
            self.write("Category: " + item["category"], 2)
            self.write("Pages: " + str(item["pages"]), 2)

        self.empty_line()
        self.output("Total Available Documents: %s" % results["total_count"])

    def _do_company_get__document(self, params, skip_prep=False):
        '''Downloads a company document. Requires a valid company number and the document's Transaction ID'''
        # Prep module
        if not skip_prep:
            self.preflight()
            self.module_pre()

        # =====================================================================================
        # Process Arguments
        # =====================================================================================
        # Check params
        if not params:
            self._help_company_get_document()
            return

        try:
            args = self._parser_company_get_document.parse_args(shlex.split(params))
            if not args:
                return  # -h/--help
        except argparse.ArgumentError as e:
            self.error(str(e))
            self.error("See 'company get-document -h' for help'")
            return

        # =====================================================================================
        # Fetch Document Data
        # =====================================================================================
        # Fetch Filing Item
        item = self._get_filing_item(args.company_number, args.document_id)
        if not item:
            self.error("No match for Company Number and/or Document ID")
            return
        metadata = self._fetch_document_metadata(item["links"]["document_metadata"])

        # =====================================================================================
        # Process Destination
        # =====================================================================================
        if not os.path.isdir(args.dest):
            self.error("Destination path is not a valid directory: %s" % args.dest)
            return

        dest = os.path.join(args.dest, "companies_house", args.company_number)
        if not os.path.isdir(dest):
            os.makedirs(dest)

        # =====================================================================================
        # Build File Data
        # =====================================================================================
        document_url = metadata["links"]["document"]
        filename = metadata["filename"]
        if not filename:
            filename = f"{item['description']}_{item['date']}"
        self.debug(f"Fetching company document '{filename}' from {document_url}. Writing to {dest}")

        # =====================================================================================
        # Fetch Document
        # =====================================================================================
        content = self._fetch_company_document(document_url)
        file_path = os.path.join(dest, filename)
        with open(file_path, "wb") as out_file:
            out_file.write(content)

        self.heading("Document Downloaded")
        self.write("Document ID: " + args.document_id, 2)
        self.write("File: " + filename, 2)
        self.write("Path: " + file_path, 2)
        self.empty_line()

    def _do_company_search(self, params, skip_prep=False):
        '''Performs a company search and prints the results'''
        # Prep module
        if not skip_prep:
            self.preflight()
            self.module_pre()

        # Check params
        if not params:
            self._help_company_search()
            return

        # =====================================================================================
        # Process Arguments
        # =====================================================================================
        try:
            args = self._parser_company_search.parse_args(shlex.split(params))
            if not args:
                return  # -h/--help
        except argparse.ArgumentError as e:
            self.error(str(e))
            self.error("See 'company search -h' for help'")
            return

        # =====================================================================================
        # Execute Search
        # =====================================================================================
        results = self._search_companies(
            args.query,
            result_limit=args.result_limit,
            exact_match=args.exact_match,
            active_only=args.active_only
        )
        if not results:
            self.output("Search yielded no results")
            return

        # =====================================================================================
        # Process Results
        # =====================================================================================
        if args.raw:
            self.json_print(results)
            return

        # Format Company Data
        for result in results:
            status_indicator = "[?]"
            status_unknown = True if "company_status" not in result else False

            # Process Company Status
            if not status_unknown:
                is_active = False if result["company_status"] == "dissolved" else True
                status_indicator = self._build_status_indicator(is_active)

            # Print General Info
            self.heading(f"{status_indicator} {result['title']}")
            self.write(f"Company Number: {result['company_number']}", 2)
            self.write(f"Type: {result['company_type']}", 2)

            # Print conditional fields
            if "company_status" in result:
                self.write(f"Status: {result['company_status'].capitalize()}", 2)
            if "date_of_creation" in result:
                self.write(f"Incorporated On: {result['date_of_creation']}", 2)

            # Print Address
            if "address" in result:
                self.empty_line()
                for field, value in result["address"].items():
                    self.write(f"{field.replace('_', ' ').capitalize()}: {value}", 2)

        self.empty_line()
        self.output("Total Results: %s" % len(results))

    # =====================================================================================
    # Help Functions
    # =====================================================================================
    def help_company(self):
        self.write(getattr(self, 'do_company').__doc__)
        self.write(f"{os.linesep}Usage: company <{'|'.join(self._get_subcommands('company'))}> [...]{os.linesep}")

    def _help_company_search(self):
        self.write(getattr(self, '_do_company_search').__doc__)
        self.empty_line()
        self.write(self._parser_company_search.format_usage())

    def _help_company_find_number(self):
        self.write(getattr(self, '_do_company_find__number').__doc__)
        self.empty_line()
        self.write(self._parser_company_find_number.format_usage())

    def _help_company_find_address(self):
        self.write(getattr(self, '_do_company_find__address').__doc__)
        self.empty_line()
        self.write(self._parser_company_find_address.format_usage())

    def _help_company_list_officers(self):
        self.write(getattr(self, '_do_company_list__officers').__doc__)
        self.empty_line()
        self.write(self._parser_company_list_officers.format_usage())

    def _help_company_list_documents(self):
        self.write(getattr(self, '_do_company_list__documents').__doc__)
        self.empty_line()
        self.write(self._parser_company_list_documents.format_usage())

    def _help_company_get_document(self):
        self.write(getattr(self, '_do_company_get__document').__doc__)
        self.empty_line()
        self.write(self._parser_company_get_document.format_usage())

    def _help_company_get_profile(self):
        self.write(getattr(self, '_do_company_get__profile').__doc__)
        self.empty_line()
        self.write(self._parser_company_get_profile.format_usage())

    def help_officer(self):
        self.write(getattr(self, 'do_officer').__doc__)
        self.write(f"{os.linesep}Usage: officer <{'|'.join(self._get_subcommands('officer'))}> [...]{os.linesep}")

    def _help_officer_search(self):
        self.write(getattr(self, '_do_officer_search').__doc__)
        self.empty_line()
        self.write(self._parser_officer_search.format_usage())

    # =====================================================================================
    # Auto-completion Functions: company
    # =====================================================================================
    def complete_company(self, text, line, *ignored):
        '''
        Auto-completion for company commands

        :param text: The subcommand text to auto-complete, which has been typed so far
        :type text: str
        :param line: The entire line that has been typed so far
        :type line: str
        :returns: List of matching subcommands, if found
        :rtype: list
        '''
        arg, params = self._parse_command(line.split(' ', 1)[1])
        subs = self._get_subcommands('company')

        # If directly matching sub-command found, auto-complete that
        if arg in subs:
            return getattr(self, '_complete_company_'+arg)(text, params)

        # Else return all available matching commands
        return [sub for sub in subs if sub.startswith(text)]

    # =====================================================================================
    # Auto-completion Functions: officer
    # =====================================================================================
    def complete_officer(self, text, line, *ignored):
        '''
        Auto-completion for officer commands

        :param text: The subcommand text to auto-complete, which has been typed so far
        :type text: str
        :param line: The entire line that has been typed so far
        :type line: str
        :returns: List of matching subcommands, if found
        :rtype: list
        '''
        arg, params = self._parse_command(line.split(' ', 1)[1])
        subs = self._get_subcommands('officer')

        # If directly matching sub-command found, auto-complete that
        if arg in subs:
            return getattr(self, '_complete_officer_'+arg)(text, params)

        # Else return all available matching commands
        return [sub for sub in subs if sub.startswith(text)]

    # =====================================================================================
    # API Functions
    # =====================================================================================
    def _search_companies(self, query, result_limit, exact_match, active_only=False):
        '''
        Performs a companies search and returns the results

        :param query: The query string
        :type query: str
        :param result_limit: The maximum number of results to return
        :type result_limit: int
        :param exact_match: Whether an exact query mathc is required
        :type exact_match: bool
        :param active_only: Whether only currently active companies should be returned
        :type active_only: bool
        :returns: List of matching companies
        :rtype: list
        '''
        companies = []

        # Build URL
        url = f"{self.URL_API}{self.EP_SEARCH_COMPANIES}?q={parse.quote_plus(query)}&items_per_page={result_limit}"

        # =====================================================================================
        # Send Request
        # =====================================================================================
        if self._test_results_company_search:
            self.debug("Loading companies search results from file")
            with open(self._test_results_company_search, "r") as results_file:
                results = json.load(results_file)
        else:
            results = self._api_request("GET", url)

        # =====================================================================================
        # Process Results
        # =====================================================================================
        for item in results["items"]:
            # Check for match
            if exact_match:
                if item["title"].lower() != query.lower():
                    continue
            if active_only:
                if item.get("company_status", "") != "active":
                    continue
            companies.append(item)

        return companies

    def _search_officers(self, query, result_limit, exact_match):
        '''
        Performs an officers search and returns the results

        :param query: The query string
        :type query: str
        :param result_limit: The maximum number of results to return
        :type result_limit: int
        :param exact_match: Whether an exact query match is required
        :type exact_match: bool
        :returns: List of matching companies
        :rtype: list
        '''
        officers = []

        # Build URL
        url = f"{self.URL_API}{self.EP_SEARCH_OFFICERS}?q={parse.quote_plus(query)}&items_per_page={result_limit}"

        # =====================================================================================
        # Send Request
        # =====================================================================================
        if self._test_results_officers_search:
            self.debug("Loading officer search results from file")
            with open(self._test_results_officers_search, "r") as results_file:
                results = json.load(results_file)
        else:
            results = self._api_request("GET", url)

        # =====================================================================================
        # Process Results
        # =====================================================================================
        for item in results["items"]:
            # Check for match
            if exact_match:
                if item["title"].lower() != query.lower():
                    continue
            officers.append(item)

        return officers

    def _get_company_profile(self, company_number):
        '''
        Gets a company's full profile

        :param company_number: The company number
        :type company_number: str
        :returns: The company's full profile data
        :rtype: dict
        '''

        # Build URL
        url = f"{self.URL_API}{self.EP_COMPANY}/{company_number}"

        # =====================================================================================
        # Send Request
        # =====================================================================================
        if self._test_results_company_profile:
            self.debug("Loading company profile data from file")
            with open(self._test_results_company_profile, "r") as results_file:
                profile = json.load(results_file)
        else:
            profile = self._api_request("GET", url)

        return profile

    def _get_company_address(self, company_number):
        '''
        Gets the registered address of the specified company

        :param company_number: The company number
        :type company_number: str
        :returns: The company's address data
        :rtype: dict
        '''

        # Build URL
        url = f"{self.URL_API}{self.EP_COMPANY}/{company_number}/{self.EP_OFFICE_ADDRESS}"

        # =====================================================================================
        # Send Request
        # =====================================================================================
        if self._test_results_address_lookup:
            self.debug("Loading company address results from file")
            with open(self._test_results_address_lookup, "r") as results_file:
                results = json.load(results_file)
        else:
            results = self._api_request("GET", url)

        return results

    def _get_company_filings(self, company_number, result_limit):
        '''
        Gets the filing history of the specified company

        :param company_number: The company number
        :type company_number: str
        :param result_limit: The maximum number of results to return
        :type result_limit: int
        :returns: The company's address data
        :rtype: dict
        '''

        # Build URL
        url = f"{self.URL_API}{self.EP_COMPANY}/{company_number}{self.EP_FILING_HISTORY}?items_per_page={result_limit}"

        # =====================================================================================
        # Send Request
        # =====================================================================================
        if self._test_results_company_docs_listing:
            self.debug("Loading company docs results from file")
            with open(self._test_results_company_docs_listing, "r") as results_file:
                results = json.load(results_file)
        else:
            results = self._api_request("GET", url)

        return results

    def _fetch_company_officers(self, company_number, result_limit):
        '''
        Gets a list of officers for the specified company

        :param company_number: The company number of the target company
        :type company_number: str
        '''
        self.debug("Getting company officers: %s" % company_number)
        officers = []

        # Build URL
        url = f"{self.URL_API}{self.EP_COMPANY}/{company_number}/officers?items_per_page={result_limit}"

        # Fetch and Process Officers
        if self._test_results_company_officers:
            self.debug("Loading company officers results from file")
            with open(self._test_results_company_officers, "r") as results_file:
                results = json.load(results_file)
        else:
            results = self._api_request("GET", url)

        # Process Items
        for item in results["items"]:
            officers.append(item)

        return officers

    def _fetch_company_document(self, url):
        '''
        Downloads a company document

        :param url: The URL to the document to download
        :type url: str
        :param dest: The destination folder to write the document to
        :type dest: str
        :returns: The document content
        :rtype: bytes
        '''
        self.debug("Fetching company document: %s" % url)

        if self._test_file_download_path:
            self.debug("Loading downloaded file from test path")
            with open(self._test_file_download_path, "rb") as download_file:
                content = download_file.read()
        else:
            content = self._download_request(url)
        return content

    def _fetch_document_metadata(self, url):
        '''
        Fetches a document's metadata

        :param url: The URL to the document metadata
        :type url: str
        :returns: The document's metadata
        :rtype: dict
        '''
        self.debug("Fetching document metadata: %s" % url)

        if self._test_file_metadata:
            self.debug("Loading document metadata from file")
            with open(self._test_file_metadata, "r") as metadata_file:
                metadata = json.loads(metadata_file.read())
        else:
            metadata = self._api_request("GET", url)
        return metadata

    def _fetch_officer_appointment(self, officer_id):
        '''
        Fetches an officer's appointment data

        :param officer_id: The Officer's ID
        :type officer_id: str
        :returns: The officer's appointment data
        :rtype: dict
        '''
        url = f"{self.URL_API}{self.EP_OFFICERS}/{officer_id}{self.EP_APPOINTMENTS}"
        appointment_data = self._api_request("GET", url)
        return appointment_data

    # =====================================================================================
    # Internal Functions
    # =====================================================================================
    def _get_filing_item(self, company_number, tid):
        '''
        Gets a Filing History Item from the API

        :param company_number: The target company number
        :type company_number: str
        :param tid: The Transaction ID of the item
        :type tid: str
        '''
        self.debug("Getting Filing Item Data: %s --> %s" % (company_number, tid))

        if self._test_filing_item:
            with open(self._test_filing_item, "r") as filing_item_file:
                self.debug("Loading filing item from file")
                item = json.loads(filing_item_file.read())
        else:
            url = f"{self.URL_API}{self.EP_COMPANY}/{company_number}{self.EP_FILING_HISTORY}/{tid}"
            item = self._api_request("GET", url)

        return item

    def _set_up_parsers(self):
        '''
        Initialises and sets up custom command argument parsers
        '''

        # =====================================================================================
        # Parser: company search
        # =====================================================================================
        self._parser_company_search = CLIParser("company search")
        self._parser_company_search.add_argument(
            "query", help="company search query"
        )
        self._parser_company_search.add_argument(
            "--result-limit", default="10", type=int, help="maximum number of results to return"
        )
        self._parser_company_search.add_argument(
            "--exact-match", action="store_true", help="perform an exact company name match "
        )
        self._parser_company_search.add_argument(
            "--raw", action="store_true",
            help="prints the raw API results instead of a formatted output"
        )
        self._parser_company_search.add_argument(
            "--active-only", action="store_true",
            help="returns only active companies"
        )

        # =====================================================================================
        # Parser: company find-number
        # =====================================================================================
        self._parser_company_find_number = CLIParser("company find-number")
        self._parser_company_find_number.add_argument(
            "query", help="company search query"
        )
        self._parser_company_find_number.add_argument(
            "--result-limit", default="10", type=int, help="maximum number of results to return"
        )
        self._parser_company_find_number.add_argument(
            "--exact-match", action="store_true", help="perform an exact company name match "
        )

        # =====================================================================================
        # Parser: company find-address
        # =====================================================================================
        self._parser_company_find_address = CLIParser("company find-address")
        self._parser_company_find_address.add_argument(
            "company_number", help="company number"
        )
        self._parser_company_find_address.add_argument(
            "--raw", action="store_true", help="prints the API results instead of a formatted output"
        )

        # =====================================================================================
        # Parser: company list-officers
        # =====================================================================================
        self._parser_company_list_officers = CLIParser("company list-officers")
        self._parser_company_list_officers.add_argument(
            "company_number", help="company number"
        )
        self._parser_company_list_officers.add_argument(
            "--result-limit", default="10", type=int, help="maximum number of officers to return"
        )
        self._parser_company_list_officers.add_argument(
            "--active-only", action="store_true", help="returns only currently active officers"
        )
        self._parser_company_list_officers.add_argument(
            "--raw", action="store_true", help="prints the API results instead of a formatted output"
        )

        # =====================================================================================
        # Parser: company list-documents
        # =====================================================================================
        self._parser_company_list_documents = CLIParser("company list-documents")
        self._parser_company_list_documents.add_argument(
            "company_number", help="company number"
        )
        self._parser_company_list_documents.add_argument(
            "--result-limit", default="10", type=int, help="maximum number of documents to return"
        )
        self._parser_company_list_documents.add_argument(
            "--raw", action="store_true", help="prints the API results instead of a formatted output"
        )

        # =====================================================================================
        # Parser: company get-document
        # =====================================================================================
        self._parser_company_get_document = CLIParser("company get-document")
        self._parser_company_get_document.add_argument(
            "company_number", help="company number"
        )
        self._parser_company_get_document.add_argument(
            "document_id", help="ID of the document to download"
        )
        self._parser_company_get_document.add_argument(
            "--dest", default=self.get_workspace().get_downloads_path(),
            help="download folder override. Defaults to workspace downloads folder"
        )

        # =====================================================================================
        # Parser: company get-profile
        # =====================================================================================
        self._parser_company_get_profile = CLIParser("company get-profile")
        self._parser_company_get_profile.add_argument(
            "company_number", help="company number"
        )
        self._parser_company_get_profile.add_argument(
            "--raw", action="store_true", help="prints the API results instead of a formatted output"
        )

        # =====================================================================================
        # Parser: officer search
        # =====================================================================================
        self._parser_officer_search = CLIParser("officer search")
        self._parser_officer_search.add_argument(
            "query", help="officer search query"
        )
        self._parser_officer_search.add_argument(
            "--result-limit", default="10", type=int, help="maximum number of results to return"
        )
        self._parser_officer_search.add_argument(
            "--exact-match", action="store_true", help="perform an exact officer name match "
        )
        self._parser_officer_search.add_argument(
            "--raw", action="store_true",
            help="prints the raw API results instead of a formatted output"
        )

    def _api_request(self, method, url):
        '''
        Performs a Companies House API Request, processing response data and handling errors and exceptions

        :param method: The HTTP method to use
        :type method: str
        :param url: The URL to request
        :type url: str
        :returns: The API Response data
        :rtype: dict
        '''

        # =====================================================================================
        # Performed Request
        # =====================================================================================
        try:
            response = self.request(method, url, headers=self._get_headers())

            # Check Response
            if response.status_code == 401:
                raise ModuleValidationException("Invalid authentication key. Please check key and try again")
            elif response.status_code == 404:
                return None
            elif response.status_code != 200:
                raise ModuleRuntimeException("Unexpected response from API: %s" % response.status_code)

            # Parse response
            results = response.json()

        # =====================================================================================
        # Exceptions Handler: JSON Decoding
        # =====================================================================================
        except JSONDecodeError as ex:
            self.debug("Bad API response: %s" % response.text)
            raise ModuleValidationException("Unexpected response from Companies House API. Please check debug output")
        # =====================================================================================
        # Exception Handler: Generic Connection Error
        # =====================================================================================
        except RequestException as ex:
            raise ModuleRuntimeException("Unable to reach Companies House API: %s" % ex)

        return results

    def _download_request(self, url):
        '''
        Performs a Companies House download request

        :param url: The URL to the target download
        :type url: str
        :returns: The downloaded content
        :rtype: any
        '''

        # =====================================================================================
        # Performed Request
        # =====================================================================================
        try:
            response = self.request("GET", url, headers=self._get_headers())

            # Check Response
            if response.status_code == 401:
                raise ModuleValidationException("Invalid authentication key. Please check key and try again")
            elif response.status_code == 404:
                return None
            elif response.status_code != 200:
                raise ModuleRuntimeException("Unexpected response from API: %s" % response.status_code)

            # Parse response
            data = response.content

        # =====================================================================================
        # Exception Handler: Generic Connection Error
        # =====================================================================================
        except RequestException as ex:
            raise ModuleRuntimeException("Unable to reach Companies House API: %s" % ex)

        return data

    def _get_headers(self):
        '''
        Builds and returns the Company House API headers

        :returns: The GitHub API headers
        :rtype: dict
        '''

        if not self._headers:
            self._headers = {
                "Authorization": "Basic " + utils.create_basic_auth_token(self._api_key, "")
            }
        return self._headers

    def _build_status_indicator(self, active):
        '''
        Builds a status indicator for an item based on whether it is active or not

        :param active: Whether the company/officer/object is active
        :type active: bool
        :returns: The Status indicator
        :rtype: str
        '''
        if active:
            indicator_color = self.CONSOLE_COLORS.COLOR_G
        else:
            indicator_color = self.CONSOLE_COLORS.COLOR_R
        return f"[{indicator_color}*{self.CONSOLE_COLORS.COLOR_N}]"
