import React, { useMemo } from "react";
import ReactFlow, { Background, Controls, MarkerType, type Edge, type Node } from "reactflow";
import type { Flow } from "./types";

type Props = {
  flow?: Flow;
};

export default function FlowGraph({ flow }: Props) {
  const { nodes, edges } = useMemo(() => {
    if (!flow) {
      return { nodes: [], edges: [] };
    }

    const graphNodes: Node[] = flow.nodes.map((node, index) => ({
      id: node.id,
      position: node.position ?? { x: (index % 4) * 260, y: Math.floor(index / 4) * 140 },
      data: { label: <NodeCard label={node.label} type={node.type} /> },
      type: "default",
      className: `flow-node flow-node-${node.type}`
    }));

    const graphEdges: Edge[] = flow.edges.map((edge) => ({
      id: edge.id,
      source: edge.source,
      target: edge.target,
      label: edge.label ?? edge.condition?.operator?.toString(),
      markerEnd: { type: MarkerType.ArrowClosed },
      animated: edge.condition?.operator === "default",
      className: edge.condition?.operator === "default" ? "fallback-edge" : undefined
    }));

    return { nodes: graphNodes, edges: graphEdges };
  }, [flow]);

  if (!flow) {
    return <div className="empty-state">Generate a flow to see the graph.</div>;
  }

  return (
    <ReactFlow nodes={nodes} edges={edges} fitView minZoom={0.25} maxZoom={1.5}>
      <Background gap={18} size={1} />
      <Controls showInteractive={false} />
    </ReactFlow>
  );
}

function NodeCard({ label, type }: { label: string; type: string }) {
  return (
    <div className="node-card">
      <span className="node-type">{type}</span>
      <strong>{label}</strong>
    </div>
  );
}
