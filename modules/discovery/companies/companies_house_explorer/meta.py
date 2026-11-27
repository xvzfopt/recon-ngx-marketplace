# =====================================================================================
# Imports: External
# =====================================================================================
from recon.sdk import ModuleMetadata
from recon.sdk import ModuleOption
from recon.sdk import validators

# =====================================================================================
# Module Metadata
# =====================================================================================
meta = ModuleMetadata(
    name="Companies House Explorer",
    authors=[
        'xvzf_opt (@xvzf_opt)',
    ],
    version="1.0.0",
    description="Explores the Companies House API and database",
    is_runnable=False,
    required_keys=["companies_house_api"],
    dependencies=[""]
)