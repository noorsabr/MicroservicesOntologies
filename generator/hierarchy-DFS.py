from owlready2 import *
import nbformat
import os

# ---------------------------------------------------------------------------
# Path configuration — all paths are resolved relative to this script's
# location so the repository works on any machine without modification.
# ---------------------------------------------------------------------------
# Root of the repository (one level up from the generator/ directory)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Input: reasoned ontology produced by the Protégé SWRL pipeline
ONTOLOGY_PATH = os.path.join(BASE_DIR, "ontologies", "big-onto")

# Output: generated EDA notebook
NOTEBOOK_OUTPUT_PATH = os.path.join(BASE_DIR, "output", "clean-hierarchy_Notebook.ipynb")

# Trace data path used inside the generated notebook cells
# (relative to the output/ directory where the notebook will be executed)
TRACES_RELATIVE_PATH = "../data/traces.json"

# Load the OWL file
onto = get_ontology(ONTOLOGY_PATH).load()

# Function to get all individuals that have both parent and sub-activity relations
def get_individuals(cls):
    individuals = []
    for i in cls.instances():
        ind_dict = {"name": i.label.first() or str(i)}
        if hasattr(i, 'hasParentActivity') and i.hasParentActivity:
            ind_dict["hasParentActivity"] = [p.label.first() or str(p) for p in i.hasParentActivity]
        if hasattr(i, 'hasSubactivity') and i.hasSubactivity:
            ind_dict["hasSubactivity"] = [sub.label.first() or str(sub) for sub in i.hasSubactivity]
        if "hasParentActivity" in ind_dict and "hasSubactivity" in ind_dict:
            individuals.append(ind_dict)
    return individuals


# Function to get the hierarchy of activities using DFS
def get_activity_hierarchy_DFS(ontology):
    # Dynamically find the class for activities if it exists
    activity_class = None
    for cls in ontology.classes():
        if 'Activity' in cls.name:
            activity_class = cls
            break

    if activity_class is None:
        raise ValueError("No class named 'Activity' found in the ontology")

    # Identify root activities (those without a parent activity)
    root_activities = [a for a in activity_class.instances() if not a.hasParentActivity]

    # Initialize the hierarchy dictionary
    hierarchy = {}
    seen_nodes = set()

    # Perform DFS to build the hierarchy
    for root in root_activities:
        stack = [(root, None, 1)]
        while stack:
            node, parent, level = stack.pop()
            if node in seen_nodes:
                continue
            seen_nodes.add(node)
            if node not in hierarchy:
                hierarchy[node] = {"level": level, "children": []}
            if parent:
                hierarchy[parent]["children"].append(node)
            children = node.hasSubactivity
            if children:
                for child in reversed(children):  # Use reversed to maintain order when using stack
                    stack.append((child, node, level + 1))
    
    return hierarchy

# Function to print the hierarchy in a readable format
def print_hierarchy(hierarchy, node=None, level=0):
    if node is None:
        # Print all root nodes
        for root in [n for n in hierarchy if hierarchy[n]["level"] == 1]:
            print_hierarchy(hierarchy, node=root, level=level)
    else:
        print("  " * level + f"- {node.label.first() or node.name}")
        for child in hierarchy[node]["children"]:
            print_hierarchy(hierarchy, node=child, level=level + 1)

# Get the activity hierarchy
hierarchy = get_activity_hierarchy_DFS(onto)

# Exclude standalone activities from the hierarchy
standalone_activities = ["ind_station_service_error", "ind_travel_service_retrieve", "ind_ticketinfo_service_error",
                         "ind_basic_service_error", "ind_travel_service_error"]

# Filter out standalone activities from the hierarchy
for activity_name in standalone_activities:
    for node in hierarchy.copy():
        if node.name == activity_name:
            del hierarchy[node]

# Print the activity hierarchy without standalone activities
print("\nActivity Hierarchy (DFS):")
print_hierarchy(hierarchy)


# Generate a Jupyter notebook for the main activity hierarchy
main_notebook = nbformat.v4.new_notebook()
main_notebook.cells = []

# Get the activity hierarchy from the ontology using DFS traversal
hierarchy = get_activity_hierarchy_DFS(onto)

# Generate cell for importing libraries
libraries_code = '''\
import plotly.express as px
import hiplot as hip
import hvplot.pandas
import holoviews as hv
import plotly
import pandas as pd
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt
import plotly.graph_objects as go
from holoviews.operation.datashader import datashade
from datetime import datetime, timezone
from plotly.subplots import make_subplots'''
main_notebook.cells.append(nbformat.v4.new_code_cell(libraries_code))

# Generate cell for extension library
extention_code = '''\
hvplot.extension('plotly', 'bokeh')'''
main_notebook.cells.append(nbformat.v4.new_code_cell(extention_code))

# Generate cell for offline rendering
offline_code = '''\
import plotly.io as pio
pio.renderers.default = "notebook"'''
main_notebook.cells.append(nbformat.v4.new_code_cell(offline_code))


# Cell for loading the JSON file
load_json_code = '''\
import json
import re

def extract_data_from_json(dataset_path):
    # Load telemetry data from the JSON file
    with open(dataset_path) as f:
        data = json.load(f)

    # Process JSON data and create a list of rows
    rows = []
    for trace in data['data']:
        for span in trace['spans']:
            service = re.sub(r'^ts-', '', span['process']['serviceName']).replace('-', '_')
            operation = span['operationName']
            service_operation_pair = f"{service}-{operation}".replace('-', '_')
            start_time = pd.to_datetime(span['startTime'], unit='us')
            duration = pd.to_timedelta(span['duration'], unit='us').total_seconds()
            end_time = start_time + pd.Timedelta(seconds=duration)
            rows.append([service, trace['traceID'], operation, span['spanID'], start_time, duration, service_operation_pair, end_time])

    # Create DataFrame from the list of rows
    df = pd.DataFrame(rows, columns=['service', 'trace_id', 'operation', 'span_id', 'start', 'duration', 'service-operation-pair', 'end'])
    return df

df = extract_data_from_json('../data/traces.json')
print(df.head())

'''
main_notebook.cells.append(nbformat.v4.new_code_cell(load_json_code))

# Generate cell for histogram
histogram_code = '''\
def plot_histogram(df, column_name, title='', xlabel='', ylabel=''):
    hist_plot = df[column_name].hvplot.hist(title=title, xlabel=xlabel, ylabel=ylabel, rot=90)
    return hist_plot'''
main_notebook.cells.append(nbformat.v4.new_code_cell(histogram_code))

# Generate cell for histogram with log
hist_log_code = '''\
def plot_histogram_log(df, column_name, title='', xlabel='', ylabel=''):
    hist_plot = df[column_name].dropna()[df[column_name]> 0].hvplot.hist(logy=True, title=title, xlabel=xlabel, ylabel=ylabel)
    return hist_plot'''
main_notebook.cells.append(nbformat.v4.new_code_cell(hist_log_code))

# Generate cell for Box plot
boxplot_code = '''\
def plot_boxplot(df, column_name, title='', label=''):
    box_plot = df[column_name].dropna().hvplot.box(title=title, label=label)
    return box_plot'''
main_notebook.cells.append(nbformat.v4.new_code_cell(boxplot_code))

# Generate cell for Box plot with logarithmic scale
boxplot_log_code = '''\
def plot_boxplot_log(df, column_name, title='', label=''):
    df[column_name] = df[column_name].apply(lambda x: x if x > 0 else np.nan)
    box_plot = df[column_name].dropna().hvplot.box(logy=True, title=title, label=label, ylabel=label)
    return box_plot'''
main_notebook.cells.append(nbformat.v4.new_code_cell(boxplot_log_code))

# Generate cell for scatter plot
scatter_code = '''\
def plot_scatter(df, x_column, y_column, title='', xlabel='', ylabel=''):
    scatter_plot = df.hvplot(x=x_column, y=y_column, kind='line', title=title)
    scatter_plot = scatter_plot.opts(title=title, xlabel=xlabel, ylabel=ylabel)
    return scatter_plot'''
main_notebook.cells.append(nbformat.v4.new_code_cell(scatter_code))

# Generate cell for scatter plot with logarithmic scale
scatter_log_code = '''\
def plot_scatter_log(df, x_column, y_column, title='', xlabel='', ylabel=''):
    scatter_plot = df.hvplot(x=x_column, y=y_column, kind='line', title=title, logy=True)
    scatter_plot = scatter_plot.opts(title=title, xlabel=xlabel, ylabel=ylabel)
    return scatter_plot'''
main_notebook.cells.append(nbformat.v4.new_code_cell(scatter_log_code))

# Generate cell for scatter plot with datashading
scatter_shade_code = '''\
def plot_scatter_shade(df, x_column, y_column, title='', xlabel='', ylabel=''):
    df[x_column] = pd.factorize(df[x_column])[0]
    scatter_plot = df.hvplot(x=x_column, y=y_column, kind='line', title=title, datashade=True)
    scatter_plot = scatter_plot.opts(title=title, xlabel=xlabel, ylabel=ylabel)
    return scatter_plot'''
main_notebook.cells.append(nbformat.v4.new_code_cell(scatter_shade_code))


# # Generate cell to visualize the span count variation based on service-operation-pair
# span_count_code = f'''\
# # Generate cell to visualize the span count variation based on service-operation-pair
# specific_pair = '{activity_name}'

# filtered_df = df[df['service-operation-pair'] == specific_pair]

# service_span_count = filtered_df.groupby('service')['span_id'].count() / filtered_df.groupby('service')['trace_id'].nunique()

# service_trace_count = filtered_df['service'].value_counts()

# barplot = sns.barplot(x=service_span_count.index, y=service_span_count.values, hue=service_trace_count[service_span_count.index])
# barplot.tick_params(axis='x', rotation=90)
# barplot.set_title("Service-span count coloured by trace count")
# barplot.legend(title="Trace count")

# plt.show()
# '''
# main_notebook.cells.append(nbformat.v4.new_code_cell(span_count_code))


# # Generate cell to visualize the span count varies across different services
# span_count_code_all_service = '''\
# # Generate cell to visualize the span count varies across different services
# service_span_count = df.groupby('service')['span_id'].count() / df.groupby('service')['trace_id'].nunique()

# service_trace_count = df['service'].value_counts()

# data = pd.DataFrame({'service': service_span_count.index,
#                      'service_span_count': service_span_count.values,
#                      'service_trace_count': service_trace_count[service_span_count.index]})

# fig = px.bar(data, x='service', y='service_span_count', color='service_trace_count',
#              title='Service-span count coloured by trace count')
# fig.update_xaxes(tickangle=90)

# fig.show()
# '''
# main_notebook.cells.append(nbformat.v4.new_code_cell(span_count_code_all_service))


# Generate cell to visualize the span count variation using hvplot
span_count_code_all_hv = '''\
# Generate cell to visualize the span count variation using hvplot
service_span_count = df.groupby('service')['span_id'].count() / df.groupby('service')['trace_id'].nunique()
service_trace_count = df['service'].value_counts()

data = pd.DataFrame({'service': service_span_count.index,
                     'service_span_count': service_span_count.values,
                     'service_trace_count': service_trace_count[service_span_count.index]})

barplot = data.hvplot.bar(x='service', y='service_span_count', by='service_trace_count', rot=90,
                          xlabel='Service', ylabel='Span Count', title='Service-wise span count coloured by trace count',
    legend='bottom_right', height=400, width=800, c='trace_count')

barplot
'''
main_notebook.cells.append(nbformat.v4.new_code_cell(span_count_code_all_hv))


# # Generate cell to visualize the span duration for specific service-operation-pair
# span_duration_code_specific = f'''\
# # Generate cell to visualize the span duration for specific service-operation-pair
# specific_pair = 'travel_service_GET'

# filtered_df = df[df['service-operation-pair'] == specific_pair]
# fig = px.line(filtered_df, x='service', y='duration', markers=True, title="Span durations by service")
# fig.update_xaxes(tickangle=90)

# fig.show()
# '''
# main_notebook.cells.append(nbformat.v4.new_code_cell(span_duration_code_specific))

   

# Generate a Jupyter notebook for each activity hierarchy
for activity, hierarchy_info in hierarchy.items():
    # Check if the activity is standalone
    if activity.name in standalone_activities:
        continue  # Skip standalone activities
    activity_name = activity.label.first()
    duration_individuals = activity.hasDuration
    start_individuals = activity.hasStart

    duration_column_name = None
    start_column_name =None

# Find the column name for duration
    for individual in duration_individuals:
        if individual.hasJSONField:
            column_individual = individual.hasJSONField[0]
            if column_individual.hasFieldName:
                duration_column_name = column_individual.hasFieldName[0]
                #has_display_name_duration = column_individual.hasDisplayName[0]
                #print(has_display_name_duration)
                break

# Find the column name for start
    for individual in start_individuals:
        if individual.hasJSONField:
            column_individual = individual.hasJSONField[0]
            if column_individual.hasFieldName:
                start_column_name = column_individual.hasFieldName[0]
                #has_display_name_start = column_individual.hasDisplayName[0]
                #print(has_display_name_start)
                break

    # Create a new notebook for the activity hierarchy
    activity_notebook = nbformat.v4.new_notebook()
    activity_notebook.cells = []


    # Markdown cell for header (activity hierarchy name)
    activity_notebook.cells.append(nbformat.v4.new_markdown_cell("#" * hierarchy[activity]["level"] + " " + "<span style=\"color:red\">" + activity.label.first() + "</span>"))


    # Generate cell for filtering the DataFrame based on service-operation-pair
    filter_code = f'''\
specific_pair = '{activity_name}'
filtered_df_{activity_name} = df[df['service-operation-pair'] == specific_pair]'''
    activity_notebook.cells.append(nbformat.v4.new_code_cell(filter_code))

    # Cell for histogram
    if duration_column_name is not None:    
        histogram_cell_code = f"plot_histogram(filtered_df_{activity_name}, '{duration_column_name}', title='{activity_name}', xlabel='Duration (ms)')"
        
    else:
        histogram_cell_code = "# Unable to create a Histogram plot because of missing activity Duration data."
    #activity_notebook.cells.append(nbformat.v4.new_code_cell(histogram_cell_code))

    # Cell for histogram with logarithmic scale
    if duration_column_name is not None:    
        histogram_log_cell_code = f"plot_histogram_log(filtered_df_{activity_name}, '{duration_column_name}', title = 'Duration of {activity.label.first()} activity (log)', xlabel='Duration (ms)')"
        
    else:
        histogram_log_cell_code = "# Unable to create a Histogram plot because of missing activity Duration data."
    #activity_notebook.cells.append(nbformat.v4.new_code_cell(histogram_log_cell_code))


     # Cell for Box plot
    if duration_column_name is not None:    
        boxplot_cell_code = f"plot_boxplot(filtered_df_{activity_name}, '{duration_column_name}', title='{activity_name}', label='Duration (ms)')"
        
    else:
        boxplot_cell_code = "# Unable to create a Box plot because of missing activity Duration data."
    #activity_notebook.cells.append(nbformat.v4.new_code_cell(boxplot_cell_code))


    # Cell for Box plot with logarithmic scale
    if duration_column_name is not None:
        boxplot_log_cell_code = f"plot_boxplot_log(filtered_df_{activity_name}, '{duration_column_name}', title = 'Duration of {activity.label.first()} (log)', label='Duration (ms)')"
    #activity_notebook.cells.append(nbformat.v4.new_code_cell(boxplot_log_cell_code))

    # Cell for scatter plot
    if duration_column_name is not None and start_column_name is not None :
        scatter_cell_code = f"plot_scatter(filtered_df_{activity_name}, '{start_column_name}', '{duration_column_name}', title='Duration timeseries of {activity_name}', xlabel= '{activity_name} - start time', ylabel='{activity_name} - duration time')"
        
    else: 
        scatter_cell_code = "# Unable to create a Scatter plot because of missing activity Beginning and Duration data."
    #activity_notebook.cells.append(nbformat.v4.new_code_cell(scatter_cell_code))

# Cell for scatter plot with logarithmic scale
    if duration_column_name is not None and start_column_name is not None :
        scatter_log_cell_code = f"plot_scatter_log(filtered_df_{activity_name}, '{start_column_name}', '{duration_column_name}', title='Duration timeseries of {activity_name} (log)', xlabel= '{activity_name} start', ylabel='{activity_name} duration')"
        
    else: 
        scatter_log_cell_code = "# Unable to create a Scatter plot because of missing activity Beginning and Duration data."
    #activity_notebook.cells.append(nbformat.v4.new_code_cell(scatter_log_cell_code))

# Cell for scatter plot with datashading
    if duration_column_name is not None and start_column_name is not None:
        scatter_shade_cell_code = f"plot_scatter_shade(filtered_df_{activity_name}, '{start_column_name}', '{duration_column_name}', title='Duration timeseries of {activity_name} (datashading)', xlabel= '{activity_name} start', ylabel='{activity_name} duration')"
        
    else:
        scatter_shade_cell_code = "#Unable to generate Scatter Plot using Datashading because of missing activity Beginning and Duration data."
    #activity_notebook.cells.append(nbformat.v4.new_code_cell(scatter_shade_cell_code))


# Initialize the variable to check sibling relations
    has_sibling_relations = False

# Get the children column names
    child_labels = []
    child_durations = []
    child_y_columns = []
    child_y_labels = []
    child_titles = []
    subactivities_with_siblings = []
    subactivities = activity.hasSubactivity
    if len(subactivities) > 1:  # Ensure there is more than one subactivity
        for subactivity in subactivities:
            if any(sibling in subactivities for sibling in subactivity.hasSiblingActivity):
                has_sibling_relations = True
                subactivities_with_siblings.append(subactivity.label.first())
                if subactivity.hasDuration:
                    durations_individual = subactivity.hasDuration[0]
                    if durations_individual.hasJSONField:
                        column_individual = durations_individual.hasJSONField[0]
                        if column_individual.hasFieldName:
                            duration = column_individual.hasFieldName[0]
                            child_durations.append(duration)
                            label_with_comment = f" Duration of {subactivity.label.first()} (ms)"
                            child_labels.append((subactivity.label.first(), label_with_comment))
                            child_y_columns.append(duration)
                            child_y_labels.append(label_with_comment)
                            child_titles.append(f"{activity_name} - {subactivity.label.first()}")

                            subactivity_names = [sub.label.first() for sub in activity.hasSubactivity]
                            print(f"Parallel coordinates will be plotted for {activity_name} and its subactivities {subactivity_names} with sibling relations.")
                        else:
                            print("No column name found for subactivity:", subactivity.label.first())
                    else:
                        print("No JSON field found for subactivity:", subactivity.label.first())
                else:
                    print("No duration found for subactivity:", subactivity.label.first())
    #     # Generate Markdown cell listing subactivities with sibling relations
    # if subactivities_with_siblings:
    #     subactivity_names = [sub.label.first() for sub in subactivities]
    #     markdown_cell_code = f"Parallel coordinates will be plotted for **{activity_name}** and its subactivities {subactivity_names} with sibling relations."
    #     activity_notebook.cells.append(nbformat.v4.new_markdown_cell(markdown_cell_code))


    if has_sibling_relations:
            # Generate cell for Parallel Coordinates
        labels = [f"{comment}" for label, comment in child_labels]
        para_cell_code = f'''
# Get the data for hiplot
parent_duration = '{activity_name}'
children_durations = {subactivity_names}
cols = [parent_duration] + children_durations

# Filter the DataFrame
df2_filtered_{activity_name} = df[df['service-operation-pair'].isin(cols)]

# Pivot the table ensuring that all operations are included
df2_hiplot_{activity_name} = df2_filtered_{activity_name}.pivot_table(index='trace_id', columns='service-operation-pair', values='duration', aggfunc='first')
    
# Reset index to make it a regular column
df2_hiplot_{activity_name} = df2_hiplot_{activity_name}.reset_index()

# Drop the trace_id column
df2_hiplot_{activity_name} = df2_hiplot_{activity_name}.drop(columns=['trace_id'])

# Create parallel coordinates plot
exp = hip.Experiment.from_dataframe(df2_hiplot_{activity_name})
display(exp.display())
'''
       # activity_notebook.cells.append(nbformat.v4.new_code_cell(para_cell_code))
    else:
        para_cell_code = "# No subactivities with hasSiblingActivity relation found for this activity."
    #    activity_notebook.cells.append(nbformat.v4.new_code_cell(para_cell_code))


    # Generate Markdown cell listing subactivities 
    if subactivities:
        subactivity_names = [sub.label.first() for sub in subactivities]
    #     markdown_cell_code_box = f"Box Plot will be plotted for **{activity_name}** and its subactivities {subactivity_names} ."
    #     activity_notebook.cells.append(nbformat.v4.new_markdown_cell(markdown_cell_code_box))

# Cell for box plots combined 
    if subactivities:
        labels = [f"{comment}" for label, comment in child_labels]
        combined_box_cell_code = f'''#Box plots  
parent_duration = '{activity_name}'
children_durations = {subactivity_names}
children_labels = {subactivity_names}
cols = [parent_duration] + children_durations

# Filter the DataFrame
df2_filtered_{activity_name} = df[df['service-operation-pair'].isin(cols)]

# Pivot the table ensuring that all operations are included
df2_hiplot_{activity_name} = df2_filtered_{activity_name}.pivot_table(index='trace_id', columns='service-operation-pair', values='duration', aggfunc='first')

# Reset index to make it a regular column
df2_hiplot_{activity_name} = df2_hiplot_{activity_name}.reset_index()

# Drop the trace_id column
df2_hiplot_{activity_name} = df2_hiplot_{activity_name}.drop(columns=['trace_id'])

# Melt the DataFrame
df_to_plot = df2_hiplot_{activity_name}.melt()

fig = make_subplots(rows=1, cols=4, shared_yaxes=True)
labels = {{'{activity_name}': '{activity_name}', **{{col: label for col, label in zip(children_durations, children_labels)}}}}

# Add box plots for each column to the subplots
for i, col in enumerate(df_to_plot['service-operation-pair'].unique(), 1):
    x_values = [labels[col]] * len(df_to_plot.loc[df_to_plot['service-operation-pair'] == col, 'value'])
    fig.add_trace(go.Box(y=df_to_plot.loc[df_to_plot['service-operation-pair'] == col, 'value'], x=x_values, name=labels[col]), row=1, col=i)

fig.update_layout(title="Comparison between sub-activities of {activity_name} pair", xaxis_title="Variables", yaxis_title="Duration (ms)", legend=dict(bgcolor='white'), plot_bgcolor='white')

fig.update_xaxes(showline=True, linewidth=2, linecolor='black', showgrid=True, gridwidth=1, gridcolor='lightgray')
fig.update_yaxes(showline=False, showgrid=True, gridwidth=1, gridcolor='lightgray')
fig.show()'''
        
    else:
        print("Not a parent Activity! ")
        combined_box_cell_code = "# Not a parent Activity!"
    #activity_notebook.cells.append(nbformat.v4.new_code_cell(combined_box_cell_code))

# Markdown and code for each visualization type
    visualization_1 = [
        ("Histogram", histogram_cell_code),
        ("Histogram with log", histogram_log_cell_code),
        ("Box Plot", boxplot_cell_code),
        ("Box Plot with log", boxplot_log_cell_code),
        ("Scatter Plot", scatter_cell_code),
        ("Scatter Plot with log", scatter_log_cell_code),
        ("Scatter Plot with data shading", scatter_shade_cell_code)
        ]


    visualization_2 = [
        ("Parallel Coordinates", para_cell_code),
        ("Combined Box Plots", combined_box_cell_code)
    ]

   # Grouping Markdown cells for the first category
    markdown_description = "#### Marginal Properties"
    activity_notebook.cells.append(nbformat.v4.new_markdown_cell(markdown_description))

    # Append visualization codes to activity's Markdown cell
    for vis_type, vis_code in visualization_1:
        markdown_description = f"##### {vis_type}"
        activity_notebook.cells.append(nbformat.v4.new_markdown_cell(markdown_description))
        activity_notebook.cells.append(nbformat.v4.new_code_cell(vis_code))

    # Grouping Markdown cells for the second category
    markdown_description2 = "#### Drill-Down Plots"
    activity_notebook.cells.append(nbformat.v4.new_markdown_cell(markdown_description2))

    # Append visualization codes to activity's Markdown cell
    for vistype, viscode in visualization_2:
        markdown_description2 = f"##### {vistype}"
        activity_notebook.cells.append(nbformat.v4.new_markdown_cell(markdown_description2))
        activity_notebook.cells.append(nbformat.v4.new_code_cell(viscode))



    # Add the cells from the activity hierarchy notebook to the main notebook
    main_notebook.cells.extend(activity_notebook.cells)

# Save the main notebook
os.makedirs(os.path.dirname(NOTEBOOK_OUTPUT_PATH), exist_ok=True)
nbformat.write(main_notebook, NOTEBOOK_OUTPUT_PATH)
print(f"Notebook saved to: {NOTEBOOK_OUTPUT_PATH}")