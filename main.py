from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any
from collections import defaultdict, deque

app = FastAPI()

# Configure CORS to allow requests from your React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://vectorshift-frontend-ten.vercel.app"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Define the request model
class Edge(BaseModel):
    id: str
    source: str
    target: str
    # Add other edge properties if needed
    sourceHandle: str = None
    targetHandle: str = None

class Node(BaseModel):
    id: str
    type: str
    position: Dict[str, float]
    data: Dict[str, Any]

class PipelineRequest(BaseModel):
    nodes: List[Node]
    edges: List[Edge]

class PipelineResponse(BaseModel):
    num_nodes: int
    num_edges: int
    is_dag: bool

def check_is_dag(nodes: List[Node], edges: List[Edge]) -> bool:
    """
    Check if the given nodes and edges form a Directed Acyclic Graph (DAG)
    using topological sort (Kahn's algorithm)
    """
    if not nodes:
        return True
    
    # Create adjacency list and count in-degrees
    adjacency_list = defaultdict(list)
    in_degree = defaultdict(int)
    
    # Initialize all nodes with 0 in-degree
    node_ids = {node.id for node in nodes}
    for node_id in node_ids:
        in_degree[node_id] = 0
    
    # Build adjacency list and count in-degrees
    for edge in edges:
        # Extract the actual node ID from the source and target
        # The edge IDs might be like "nodeId-handleId", so we need to extract just the nodeId
        source_node = edge.source.split('-')[0] if '-' in edge.source else edge.source
        target_node = edge.target.split('-')[0] if '-' in edge.target else edge.target
        
        # For the actual node IDs from the edges
        # Looking at the frontend code, the edge source/target are the full node IDs
        source_node = edge.source
        target_node = edge.target
        
        adjacency_list[source_node].append(target_node)
        in_degree[target_node] += 1
    
    # Find all nodes with in-degree 0
    queue = deque()
    for node_id in node_ids:
        if in_degree[node_id] == 0:
            queue.append(node_id)
    
    # Process nodes in topological order
    processed_count = 0
    while queue:
        current = queue.popleft()
        processed_count += 1
        
        # Reduce in-degree for all neighbors
        for neighbor in adjacency_list[current]:
            in_degree[neighbor] -= 1
            if in_degree[neighbor] == 0:
                queue.append(neighbor)
    
    # If we processed all nodes, it's a DAG
    return processed_count == len(node_ids)

@app.get("/")
def read_root():
    """Root endpoint to check if the server is running"""
    return {"message": "VectorShift Backend API is running!"}

@app.post("/pipelines/parse", response_model=PipelineResponse)
async def parse_pipeline(pipeline: PipelineRequest):
    """
    Parse the pipeline to:
    1. Count the number of nodes
    2. Count the number of edges
    3. Check if the pipeline forms a DAG
    """
    try:
        num_nodes = len(pipeline.nodes)
        num_edges = len(pipeline.edges)
        is_dag = check_is_dag(pipeline.nodes, pipeline.edges)
        
        return PipelineResponse(
            num_nodes=num_nodes,
            num_edges=num_edges,
            is_dag=is_dag
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))