# Trust-in-Multi-Agent-Supply-Chains
Trust verification in multi-agent supply chains under truthful, deceptive and withheld information sharing

To run the models, please copy the following commands in your terminal;
Requires MCMAS v1.3.0 (download from https://vas.doc.ic.ac.uk/software/mcmas/)

# Clone the repo
git clone https://github.com/lbaksi/Trust-in-Multi-Agent-Supply-Chains.git
cd Trust-in-Multi-Agent-Supply-Chains

# Run each model (adjust MCMAS path for your machine)

# Truthful Model: 
./mcmas -v 2 ~/Trust-in-Multi-Agent-Supply-Chains/models/Truthful_final.ispl

# Deceptive Model:
./mcmas -v 2 ~/Trust-in-Multi-Agent-Supply-Chains/models/Deceptive_final.ispl

# Withheld Model:
./mcmas -v 2 ~/Trust-in-Multi-Agent-Supply-Chains/models/Withheld_final.ispl
