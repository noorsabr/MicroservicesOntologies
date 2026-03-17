import json
import os
import networkx as nx
import matplotlib.pyplot as plt

# ---------------------------------------------------------------------------
# Path configuration — all paths are resolved relative to this script's
# location so the repository works on any machine without modification.
# ---------------------------------------------------------------------------
# Root of the repository (one level up from the generator/ directory)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Input: Jaeger trace data
log_file_path = os.path.join(BASE_DIR, "data", "traces.json")

# Output: SVG call-graph visualisation
SVG_OUTPUT_PATH = os.path.join(BASE_DIR, "output", "service_operation_pairs.svg")

def process_json_file(file_path):
    # Initialize a set to store unique (service, operation) pairs
    service_operation_pairs = set()

    # Open the JSON file and load the data
    with open(file_path, 'r') as file:
        data = json.load(file)

    # Function to recursively traverse the JSON structure and extract (service, operation) pairs
    def traverse(span):
        operation_name = span['operationName']
        service_name = span['process']['serviceName']
        service_operation_pairs.add((service_name, operation_name))
        if 'references' in span:
            for reference in span['references']:
                if reference['refType'] == 'CHILD_OF':
                    traverse(reference['span'])

    # Traverse each span object in the trace data
    for trace in data['data']:
        for span in trace['spans']:
            traverse(span)

    return service_operation_pairs

# Load JSON and process to create service-operation pairs
service_operation_pairs = process_json_file(log_file_path)

# Create directed graph
G = nx.DiGraph()

# Add nodes
for service, operation in service_operation_pairs:
    node_label = f"{service} - {operation}"
    G.add_node(node_label)

# Connect nodes based on CHILD_OF relationships
with open(log_file_path, 'r') as file:
    data = json.load(file)
    for trace in data['data']:
        for span in trace['spans']:
            if 'references' in span:
                for reference in span['references']:
                    if reference['refType'] == 'CHILD_OF':
                        child_service = span['process']['serviceName']
                        child_operation = span['operationName']
                        parent_span_id = reference['span']['spanID']
                        for parent_trace in data['data']:
                            for parent_span in parent_trace['spans']:
                                if parent_span['spanID'] == parent_span_id:
                                    parent_service = parent_span['process']['serviceName']
                                    parent_operation = parent_span['operationName']
                                    child_label = f"{child_service} - {child_operation}"
                                    parent_label = f"{parent_service} - {parent_operation}"
                                    G.add_edge(child_label, parent_label)

# Identify all leaf and root nodes in the graph
leaf_nodes = [node for node in G.nodes if G.out_degree(node) == 0]
root_nodes = [node for node in G.nodes if G.in_degree(node) == 0]


# Longest path search from leaf to root using DFS across components
longest_path = []
for component in nx.weakly_connected_components(G):
    subgraph = G.subgraph(component)
    for leaf in [n for n in subgraph.nodes if subgraph.out_degree(n) == 0]:
        for root in [n for n in subgraph.nodes if subgraph.in_degree(n) == 0]:
            if nx.has_path(subgraph, source=root, target=leaf):
                path = nx.shortest_path(subgraph, source=root, target=leaf)
                if len(path) > len(longest_path):
                    longest_path = path


# Visualization with highlighted longest path if exists
pos = nx.nx_agraph.graphviz_layout(G, prog='dot')
plt.figure(figsize=(16, 20))

# Draw all nodes and edges
nx.draw_networkx_nodes(G, pos, node_color="skyblue")
nx.draw_networkx_edges(G, pos, edge_color="black", arrowsize=20)
nx.draw_networkx_labels(G, pos, font_size=8)


plt.title("Longest Path from Root to Leaf in Service-Operation Graph")
plt.axis('off')
os.makedirs(os.path.dirname(SVG_OUTPUT_PATH), exist_ok=True)
plt.savefig(SVG_OUTPUT_PATH, format="svg")
print(f"Graph saved to: {SVG_OUTPUT_PATH}")
plt.show()
