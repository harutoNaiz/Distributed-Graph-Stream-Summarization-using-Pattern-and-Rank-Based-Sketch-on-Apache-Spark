# Distributed Graph Stream Processing using Adaptive Hash Sketch on Apache Spark

[![ci](https://github.com/harutoNaiz/Distributed-Graph-Stream-Summarization-using-Pattern-and-Rank-Based-Sketch-on-Apache-Spark/actions/workflows/ci.yml/badge.svg)](https://github.com/harutoNaiz/Distributed-Graph-Stream-Summarization-using-Pattern-and-Rank-Based-Sketch-on-Apache-Spark/actions/workflows/ci.yml)

<h4>Check Out the Explanation and Demonstration Here for a Better Understanding ⬇️ </h4> <pre><a href="https://youtu.be/oTdzWLTgmnw" target="_blank"><code>https://youtu.be/oTdzWLTgmnw</code></a></pre>

<p>
A system for <b>real-time processing and querying of graph streams</b>. 
This project introduces a novel adaptive hash-based approach
to distributed graph stream processing using <b>Apache Spark</b>, enabling low-latency analytics over high-throughput streaming graph data.
</p>

<hr>

<h2>Measured against exact answers (December 2026)</h2>

<p>
I came back to this project and checked it against ground truth: <code>scripts/measure.py</code> streams the first 5,000
edges of the bundled web-NotreDame graph (each edge 1-3 times, seeded, so every edge has a known weight) into a sketch
of width 30, depth 2, and queries every edge.
</p>

<table>
  <tr><th></th><th>before</th><th>after the fix</th></tr>
  <tr><td>edges the sketch can't find (lost on insert)</td><td>21%</td><td><b>0%</b></td></tr>
  <tr><td>weights returned exactly</td><td>28%</td><td><b>100%</b></td></tr>
  <tr><td>memory (Python allocations) vs a plain dict of exact weights</td><td>0.4 MB vs 0.14 MB</td><td>0.7 MB vs 0.14 MB</td></tr>
  <tr><td>updates per second (one laptop core)</td><td>547</td><td>927</td></tr>
</table>

<p>Two bugs, both fixed with tests (<code>tests/test_sketch.py</code>, which fail on the old code):</p>
<ul>
  <li><b>Inserts were silently dropped.</b> An edge whose candidate cells were all full was discarded unless more than 80% of
  all cells were full. It now goes to an exact overflow table, or triggers the expansion as before.</li>
  <li><b>Weights were averaged.</b> A cell kept one weight for up to 3 edges, and a query returned that weight divided by the
  number of edges in the cell. Each stored edge now keeps its own weight.</li>
</ul>

<p>
What the numbers also say: this structure stores every edge's key exactly, so it is a hash index, not a compact
(lossy) sketch, and it uses more memory than a dictionary. A sketch that saves memory gives up exactness, as a
Count-Min sketch or GSS does. Raw results: <code>results/before.json</code>, <code>results/after.json</code>. CI runs the
tests and the measurement on every push.
</p>

<hr>

<h2>Mathematical Foundations & Overview</h2>

<p>
Our system processes a dynamic graph stream <code>S = {e₁, e₂, ..., eₜ}</code>, where each edge <code>e = (s, d, t, w)</code> represents a connection from node <code>s</code> to node <code>d</code> at time <code>t</code> with weight <code>w &gt; 0</code>.
</p>

<ul>
  <li>Unlike static methods, this system supports <b>real-time updates and queries</b> on continuously evolving graphs.</li>
  <li>We introduce a self-designed <b>adaptive hash sketch</b> that dynamically expands its hash space to handle collisions while maintaining query accuracy.</li>
</ul>

<p style="text-align: center;">
  <img src="assets/_architecture.png" alt="System Architecture Diagram" style="width: 40%; height: auto; border: 1px solid #ccc; padding: 4px;">
</p>

<h3>1. Adaptive Hash Function Strategy</h3>
<p>
Each node is hashed using multiple hash functions to generate hash patterns:
</p>
<pre><code>H_k(s) = MD5(s + k) mod W</code></pre>
<pre><code>H_k(d) = MD5(d + k) mod W</code></pre>
<p>
Where <code>k</code> ranges from <code>0</code> to <code>current_hash_count - 1</code>, and <code>W</code> is the sketch width.
</p>

<h3>2. Dynamic Hash Space Expansion</h3>
<p>
The system monitors collision rates and automatically expands the hash space when needed:
</p>
<pre><code>collision_rate = full_cells / total_cells</code></pre>
<pre><code>if collision_rate > 0.8: current_hash_count += depth</code></pre>
<p>
When expansion occurs, existing data is redistributed across the new hash space to maintain accuracy.
</p>

<h3>3. Sketch Insertion Logic</h3>
<p>
We maintain a dynamic hash structure <code>Sketch[k][i][j]</code> where:
</p>
<ul>
  <li><code>k</code> is the hash function index (expandable)</li>
  <li><code>i, j</code> are hash coordinates from <code>H_k(s)</code> and <code>H_k(d)</code></li>
</ul>

<p>For each edge insertion:</p>
<ul>
  <li>Try to place the edge in the first available cell across all hash functions</li>
  <li>If the edge already exists → accumulate weight</li>
  <li>If all cells are full and collision rate is high → expand hash functions</li>
  <li>Redistribute existing data after expansion</li>
</ul>

<h3>4. Edge Weight Query</h3>
<p>
To estimate the weight of an edge <code>(s, d)</code>:
</p>
<ol>
  <li>Compute hash patterns for both nodes across all hash functions</li>
  <li>Search for the edge in corresponding cells</li>
  <li>Return the weight stored with that edge (exact), or 0 if it was never seen</li>
</ol>

<h3>5. Reachability Query</h3>
<p>
Given nodes <code>A</code> and <code>C</code>, returns whether the direct edge <code>A → C</code> has been seen, by looking in that edge's own cells (and the overflow table). It answers direct edges only, not multi-hop paths.
</p>

<h3>Applications</h3>
<ul>
  <li>Social networks: connection strength estimation, relationship tracking</li>
  <li>Network monitoring: traffic flow analysis and congestion detection</li>
  <li>Financial systems: transaction pattern analysis and fraud detection</li>
  <li>Web analytics: user journey mapping and clickstream analysis</li>
</ul>

<hr>

<h2>Key Features</h2>
<ul>
  <li><b>Adaptive Hash Expansion</b> with dynamic collision detection and automatic hash space scaling for optimal memory utilization</li>
  <li><b>Apache Spark Integration</b> using structured streaming and batch-wise transformations for scalable distributed edge processing</li>
  <li><b>Client-Server Query Engine</b> designed to support real-time estimation of edge weights and direct reachability queries</li>
  <li><b>Self-Optimizing Structure</b> ensuring efficient ingestion and processing of continuously evolving graph data</li>
</ul>

<hr>

<h2>Architecture</h2>
<p>The system is composed of three modular components:</p>
<ol>
  <li><b>Adaptive Sketching Module:</b> Maintains a dynamically expanding in-memory hash structure with intelligent collision handling</li>
  <li><b>Distributed Spark Backend:</b> Processes edge updates in batches across cluster nodes using Spark DataFrame APIs and streaming aggregators</li>
  <li><b>Client-Server Interface:</b> Handles external query requests, provides real-time statistics, and supports concurrent sessions</li>
</ol>

<hr>

<h2>Tech Stack</h2>
<ul>
  <li><b>Apache Spark</b> – Stream processing and distributed data transformations</li>
  <li><b>Python</b> – Core implementation of the adaptive sketching logic and server infrastructure</li>
  <li><b>Socket Programming</b> – TCP-based client-server communication for real-time interaction</li>
  <li><b>Structured Streaming</b> – Incremental data ingestion with adaptive batch processing</li>
</ul>

<hr>

<h2>Getting Started</h2>
<ol>
  <li>Clone the repository:<br>
    <pre><code>git clone https://github.com/harutoNaiz/Distributed-Graph-Stream-Processing-using-Adaptive-Hash-Sketch-on-Apache-Spark.git</code></pre>
  </li>
  <li>Install Spark</li>
  <li>Navigate to the server's dir and run : </li>
  <pre><code>python server.py</code></pre>
  <li>Use the client script to issue queries such as reachability and edge weight estimation by making changes in the config and run : </li>
  <pre><code>python client.py</code></pre>
</ol>



<h2>Example Query</h2>
<pre><code>Client sends: 
  [SERVER] Config received:
  → Width: 1000
  → Depth: 5
  → Pattern Length: 8
  → Conflict Limit: 3
  → File Path: ......example dataset
  → Batch Size: 1000
  → Queries: [(4, 78), (5, 10)]
<hr>
Server responds: 
  --- Adaptive Hash Sketch Results ---
  4 -> 78
  Edge Weight: 1.00
  Reachable: True
  5 -> 10
  Edge Weight: 0.00
  Reachable: False
<hr>
=== Sketch Statistics ===
  Hash Functions: 5
  Total Edges: 665946
  Total Weight: 665946.00
  Occupied Cells: 470953/5000000
  Occupancy Rate: 9.42%
</code></pre>

<hr>

<h2>AI assistance</h2>
<p>
The 2025 code is mine. The December 2026 audit (the measurement script, the two fixes, the tests and CI) was done with
Claude Code (Anthropic's coding agent), under the rule that every number in this README comes from a committed result.
</p>
