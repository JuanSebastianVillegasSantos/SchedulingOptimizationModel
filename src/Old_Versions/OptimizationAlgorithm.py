"""
Optimization Algorithm for Scheduling - Simplified Input Interface
Uses model_inputs, model_parameters, and distances dataframes to run ACO optimization
"""

import numpy as np
import pandas as pd
import random
from typing import List, Dict, Any, Tuple, Optional


class CapacitatedTimeWindowACO:
    """
    Ant Colony Optimization for Capacitated Vehicle Routing with Time Windows.
    Simplified interface using three dataframes: model_inputs, model_parameters, distances.
    """
    
    def __init__(
        self,
        model_inputs: pd.DataFrame,
        model_parameters: pd.DataFrame,
        distances_df: pd.DataFrame
    ):
        """
        Initialize ACO solver from simplified dataframe inputs.
        
        Args:
            model_inputs: DataFrame with columns:
                - DestCityStateZip, CityNameDest, StateCodeDest, PostalCodeDest,
                - LatitudeDest, LongitudeDest, TotalDemandWeight,
                - TotalDemandHandlingUnits, TotalDemandPieces, ServiceTimes,
                - Stop Charge, a, b, OrderIds
            model_parameters: DataFrame with columns ['Parameter', 'Value']
                - Should contain: n_ants, n_iterations, alpha, beta, evaporation_rate,
                  pheromone_intensity, vehicle_capacity, Depot
            distances_df: DataFrame with columns:
                - Origin, OriginCity, OriginState, OriginZip, Destination,
                - DestinationCity, DestinationState, DestinationZip, Distance,
                - LinehaulPerMile, travelTime
        """
        print("="*60)
        print("INITIALIZING CAPACITATED TIME WINDOW ACO SOLVER")
        print("="*60)
        
        # Store original dataframes
        self.model_inputs = model_inputs.copy()
        self.model_parameters = model_parameters.copy()
        self.distances_df = distances_df.copy()
        
        # Extract parameters
        self._extract_parameters()
        
        # Build cost matrix and mappings
        self._build_cost_matrix()
        
        # Build orders_by_dest from model_inputs
        self._build_orders_by_dest()
        
        # Build time windows and service times arrays
        self._build_time_and_service_arrays()
        
        # Initialize pheromones
        self.pheromones = np.ones((self.n_cities, self.n_cities)) * self.pheromone_intensity
        
        print(f"\nSolver initialized successfully!")
        print(f"  - Cities: {self.n_cities}")
        print(f"  - Depot: {self.depot_key} (index {self.depot_index})")
        print(f"  - Vehicle capacity: {self.vehicle_capacity}")
        print(f"  - Number of vehicles: {self.n_vehicles}")
        print(f"  - Destinations with orders: {len(self.orders_by_dest)}")
        print("="*60 + "\n")
    
    def _extract_parameters(self):
        """Extract parameters from model_parameters dataframe."""
        print("\n[1/5] Extracting parameters...")
        
        # Convert to dict for easy lookup
        params_dict = dict(zip(
            self.model_parameters['Parameter'].str.strip(),
            self.model_parameters['Value']
        ))
        
        # Extract ACO parameters with defaults
        self.n_ants = int(params_dict.get('n_ants', 10))
        self.n_iterations = int(params_dict.get('n_iterations', 100))
        self.alpha = float(params_dict.get('alpha', 1.0))
        self.beta = float(params_dict.get('beta', 2.0))
        self.evaporation_rate = float(params_dict.get('evaporation_rate', 0.5))
        self.pheromone_intensity = float(params_dict.get('pheromone_intensity', 1.0))
        self.vehicle_capacity = float(params_dict.get('vehicle_capacity', 40000))
        
        # Extract depot information
        depot_value = params_dict.get('Depot', '')
        self.depot_key = str(depot_value).strip()
        
        # Calculate number of vehicles needed based on total demand
        total_demand = self.model_inputs['TotalDemandWeight'].sum()
        self.n_vehicles = int(total_demand / self.vehicle_capacity) + 1
        
        print(f"  ✓ ACO Parameters: ants={self.n_ants}, iterations={self.n_iterations}")
        print(f"  ✓ Alpha={self.alpha}, Beta={self.beta}")
        print(f"  ✓ Vehicle capacity={self.vehicle_capacity}")
        print(f"  ✓ Total demand={total_demand:.0f} lbs")
        print(f"  ✓ Number of vehicles={self.n_vehicles}")
        print(f"  ✓ Depot={self.depot_key}")
    
    def _build_cost_matrix(self):
        """Build cost matrix from distances dataframe."""
        print("\n[2/5] Building cost matrix...")
        
        # Create Origin and Destination keys (CityStateZip format)
        self.distances_df['OriginKey'] = (
            self.distances_df['OriginCity'].astype(str) + ', ' +
            self.distances_df['OriginState'].astype(str) + ' ' +
            self.distances_df['OriginZip'].astype(str)
        )
        self.distances_df['DestKey'] = (
            self.distances_df['DestinationCity'].astype(str) + ', ' +
            self.distances_df['DestinationState'].astype(str) + ' ' +
            self.distances_df['DestinationZip'].astype(str)
        )
        
        # Calculate cost = Distance * LinehaulPerMile
        self.distances_df['Cost'] = (
            self.distances_df['Distance'] * self.distances_df['LinehaulPerMile']
        )
        
        # Get unique locations (union of origins and destinations from distances + model_inputs)
        all_locations = set()
        all_locations.update(self.distances_df['OriginKey'].unique())
        all_locations.update(self.distances_df['DestKey'].unique())
        all_locations.update(self.model_inputs['DestCityStateZip'].unique())
        
        # Ensure depot is included
        all_locations.add(self.depot_key)
        
        # Create index mapping
        self.node_order = sorted(all_locations)
        self.dest_index_map = {loc: idx for idx, loc in enumerate(self.node_order)}
        self.n_cities = len(self.node_order)
        
        # Find depot index
        self.depot_index = self.dest_index_map.get(self.depot_key)
        if self.depot_index is None:
            raise ValueError(f"Depot '{self.depot_key}' not found in locations!")
        
        # Initialize cost matrix with large values (infinity)
        self.cost_matrix = np.full((self.n_cities, self.n_cities), np.inf)
        
        # Initialize travel time matrix
        self.travel_time_matrix = np.full((self.n_cities, self.n_cities), np.inf)
        
        # Fill diagonal with zeros
        np.fill_diagonal(self.cost_matrix, 0)
        np.fill_diagonal(self.travel_time_matrix, 0)
        
        # Fill cost matrix from distances dataframe
        matched_count = 0
        for _, row in self.distances_df.iterrows():
            orig_key = row['OriginKey']
            dest_key = row['DestKey']
            cost = row['Cost']
            travel_time = row.get('travelTime', row['Distance'] / 50.0)  # Default: 50 mph if no travelTime
            
            orig_idx = self.dest_index_map.get(orig_key)
            dest_idx = self.dest_index_map.get(dest_key)
            
            if orig_idx is not None and dest_idx is not None:
                self.cost_matrix[orig_idx, dest_idx] = cost
                self.travel_time_matrix[orig_idx, dest_idx] = travel_time
                matched_count += 1
        
        # Check for destinations in model_inputs that don't have distance data
        missing_dests = []
        for dest in self.model_inputs['DestCityStateZip'].unique():
            if dest == self.depot_key:
                continue
            dest_idx = self.dest_index_map.get(dest)
            if dest_idx is not None:
                # Check if there's a path from depot to this destination
                if np.isinf(self.cost_matrix[self.depot_index, dest_idx]):
                    missing_dests.append(dest)
        
        if missing_dests:
            print(f"  ⚠ WARNING: {len(missing_dests)} destinations lack distance data from depot:")
            for dest in missing_dests[:5]:
                print(f"      - {dest}")
            if len(missing_dests) > 5:
                print(f"      ... and {len(missing_dests) - 5} more")
        
        print(f"  ✓ Cost matrix: {self.n_cities}x{self.n_cities}")
        print(f"  ✓ Matched {matched_count} origin-destination pairs")
        print(f"  ✓ Depot index: {self.depot_index}")
    
    def _build_orders_by_dest(self):
        """Build orders_by_dest dictionary from model_inputs."""
        print("\n[3/5] Building orders by destination...")
        
        self.orders_by_dest = {}
        discarded_count = 0
        
        for _, row in self.model_inputs.iterrows():
            dest = row['DestCityStateZip']
            
            # Skip if destination not in dest_index_map
            if dest not in self.dest_index_map:
                discarded_count += 1
                print(f"  ⚠ WARNING: Discarding destination '{dest}' (not in distance matrix)")
                continue
            
            # Skip depot itself as a customer destination
            if dest == self.depot_key:
                continue
            
            # Parse OrderIds (should be a list)
            order_ids = row.get('OrderIds', [])
            if not isinstance(order_ids, list):
                # Try to parse if it's a string
                if isinstance(order_ids, str):
                    order_ids = [oid.strip() for oid in order_ids.split(',') if oid.strip()]
                else:
                    order_ids = []
            
            # Get demand weight
            total_weight = row.get('TotalDemandWeight', 0.0)
            
            # Create order records - each OrderId becomes a separate order
            if order_ids:
                # Distribute weight equally among orders
                weight_per_order = total_weight / len(order_ids) if len(order_ids) > 0 else 0.0
                
                orders_list = []
                for order_id in order_ids:
                    order_record = {
                        'OrderId': order_id,
                        'Wt_GrossTot': weight_per_order,
                        'ServiceTime': row.get('ServiceTimes', 1.0)
                    }
                    orders_list.append(order_record)
                
                self.orders_by_dest[dest] = orders_list
            else:
                # No specific order IDs, create a single generic order
                order_record = {
                    'OrderId': f"{dest}_order",
                    'Wt_GrossTot': total_weight,
                    'ServiceTime': row.get('ServiceTimes', 1.0)
                }
                self.orders_by_dest[dest] = [order_record]
        
        total_orders = sum(len(orders) for orders in self.orders_by_dest.values())
        print(f"  ✓ Created orders for {len(self.orders_by_dest)} destinations")
        print(f"  ✓ Total orders: {total_orders}")
        if discarded_count > 0:
            print(f"  ⚠ Discarded {discarded_count} destinations without distance data")
    
    def _build_time_and_service_arrays(self):
        """Build time_windows and service_times arrays indexed by city index."""
        print("\n[4/5] Building time windows and service times...")
        
        # Initialize arrays with default values
        self.time_windows = [(0.0, 24.0)] * self.n_cities  # Default: open all day
        self.service_times = [1.0] * self.n_cities  # Default: 1 hour service time
        
        # Fill in actual values from model_inputs
        for _, row in self.model_inputs.iterrows():
            dest = row['DestCityStateZip']
            dest_idx = self.dest_index_map.get(dest)
            
            if dest_idx is None:
                continue
            
            # Extract time window (a, b)
            a = row.get('a', 0.0)
            b = row.get('b', 24.0)
            
            # Handle potential NaN values
            if pd.isna(a):
                a = 0.0
            if pd.isna(b):
                b = 24.0
            
            self.time_windows[dest_idx] = (float(a), float(b))
            
            # Extract service time
            service_time = row.get('ServiceTimes', 1.0)
            if pd.isna(service_time):
                service_time = 1.0
            self.service_times[dest_idx] = float(service_time)
        
        # Set depot time window and service time
        self.time_windows[self.depot_index] = (0.0, 24.0)
        self.service_times[self.depot_index] = 0.0
        
        print(f"  ✓ Time windows configured for {self.n_cities} locations")
        print(f"  ✓ Service times configured for {self.n_cities} locations")
    
    def run(self):
        """Run the ACO algorithm."""
        print("\n[5/5] Running ACO optimization...")
        print(f"  - Iterations: {self.n_iterations}")
        print(f"  - Ants per iteration: {self.n_ants}")
        print("-"*60)
        
        best_solution = None
        best_cost = float("inf")
        history = []
        
        for iteration in range(self.n_iterations):
            all_solutions = []
            
            for ant in range(self.n_ants):
                routes, cost = self._construct_solution()
                all_solutions.append((routes, cost))
                
                if cost < best_cost:
                    best_cost = cost
                    best_solution = routes
            
            # Update pheromones
            self._update_pheromones([r for r, c in all_solutions], [c for r, c in all_solutions])
            history.append((iteration, best_cost))
            
            # Progress report every 10 iterations
            if (iteration + 1) % 10 == 0 or iteration == 0:
                print(f"  Iteration {iteration + 1}/{self.n_iterations} - Best cost: {best_cost:.2f}")
        
        print("-"*60)
        print(f"✓ Optimization complete! Final cost: {best_cost:.2f}")
        
        # Summarize solution
        summary = self._summarize_solution(best_solution)
        
        return {
            "best_routes": best_solution,
            "best_cost": best_cost,
            "history": history,
            **summary
        }
    
    def _construct_solution(self):
        """Construct a solution using multiple vehicles based on fleet size."""
        # Make a copy of orders pool for this ant
        remaining_orders = {d: [dict(o) for o in orders] for d, orders in self.orders_by_dest.items()}
        
        routes = []
        total_cost = 0.0
        
        # Build routes for multiple vehicles
        for vehicle_id in range(1, self.n_vehicles + 1):
            route = {"vehicle_id": vehicle_id, "stops": [], "load": 0.0, "cost": 0.0}
            current_idx = self.depot_index
            current_time = self.time_windows[self.depot_index][0]
            remaining_capacity = self.vehicle_capacity
            
            # Start at depot
            depot_stop = {
                "dest_idx": self.depot_index,
                "dest_name": self.depot_key,
                "orders": [],
                "arrival": current_time,
                "departure": current_time
            }
            route["stops"].append(depot_stop)
            
            # Build route for this vehicle
            iteration = 0
            while True:
                iteration += 1
                candidates = self._get_candidates(
                    current_idx, current_time, remaining_capacity, remaining_orders
                )
                
                if not candidates:
                    break
                
                # Select next destination using ACO probabilities
                dest, dest_idx, order, travel_cost, arrival = self._select_destination(
                    candidates, current_idx
                )
                
                # Add order to route
                stop = next((s for s in route["stops"] if s["dest_idx"] == dest_idx), None)
                if stop is None:
                    stop = {
                        "dest_idx": dest_idx,
                        "dest_name": dest,
                        "orders": [],
                        "arrival": None,
                        "departure": None
                    }
                    route["stops"].append(stop)
                
                # Update timings
                arrival_time = max(arrival, self.time_windows[dest_idx][0])
                service_time = order.get("ServiceTime", 1.0)
                departure_time = arrival_time + service_time
                
                stop["orders"].append(order)
                stop["arrival"] = arrival_time
                stop["departure"] = departure_time
                
                # Update route state
                weight = order.get("Wt_GrossTot", 0.0)
                route["load"] += weight
                route["cost"] += travel_cost
                remaining_capacity -= weight
                current_idx = dest_idx
                current_time = departure_time
                
                # Remove assigned order
                remaining_orders[dest] = [o for o in remaining_orders[dest] if o["OrderId"] != order["OrderId"]]
            
            # Add route to solution
            routes.append(route)
            total_cost += route["cost"]
            
            # Stop creating routes if all orders assigned
            if all(len(orders) == 0 for orders in remaining_orders.values()):
                break
        
        return routes, total_cost
    
    def _get_candidates(self, current_idx, current_time, remaining_capacity, remaining_orders):
        """Get feasible candidate destinations."""
        candidates = []
        
        for dest, orders in remaining_orders.items():
            if not orders:
                continue
            
            dest_idx = self.dest_index_map.get(dest)
            if dest_idx is None or dest_idx == self.depot_index:
                continue
            
            if not (0 <= dest_idx < self.n_cities):
                continue
            
            travel_cost = self.cost_matrix[current_idx, dest_idx]
            if np.isinf(travel_cost) or travel_cost <= 0:
                continue
            
            # Use actual travel time from matrix
            travel_time = self.travel_time_matrix[current_idx, dest_idx]
            if np.isinf(travel_time):
                # Fallback: estimate from cost (assuming ~$2.50/mile and 50 mph)
                travel_time = (travel_cost / 2.5) / 50.0
            
            for order in orders:
                weight = order.get("Wt_GrossTot", 0.0)
                if weight > remaining_capacity:
                    continue
                
                arrival = current_time + travel_time
                window_start, window_end = self.time_windows[dest_idx]
                
                if arrival <= window_end:
                    candidates.append((dest, dest_idx, order, travel_cost, arrival))
        
        return candidates
    
    def _select_destination(self, candidates, current_idx):
        """Select destination using ACO pheromone and heuristic."""
        scores = []
        for dest, dest_idx, order, travel_cost, arrival in candidates:
            tau = self.pheromones[current_idx, dest_idx] ** self.alpha
            eta = (1.0 / (travel_cost + 1e-9)) ** self.beta
            scores.append(tau * eta)
        
        total = sum(scores)
        if total <= 0:
            choice = random.randrange(len(candidates))
        else:
            probs = [s / total for s in scores]
            r = random.random()
            cum = 0.0
            choice = 0
            for idx, p in enumerate(probs):
                cum += p
                if r <= cum:
                    choice = idx
                    break
        
        return candidates[choice]
    
    def _update_pheromones(self, solutions, costs):
        """Update pheromone trails."""
        # Evaporation
        self.pheromones *= (1.0 - self.evaporation_rate)
        
        # Deposit
        for routes, cost in zip(solutions, costs):
            if cost <= 0:
                continue
            deposit = self.pheromone_intensity / cost
            
            for route in routes:
                stops_seq = [s["dest_idx"] for s in route["stops"]]
                for i in range(len(stops_seq) - 1):
                    a, b = stops_seq[i], stops_seq[i + 1]
                    self.pheromones[a, b] += deposit
                    self.pheromones[b, a] += deposit
    
    def _summarize_solution(self, routes):
        """Summarize solution statistics."""
        if not routes:
            return {
                "vehicles_used": 0,
                "avg_utilization": 0.0,
                "total_orders_served": 0,
                "unassigned_orders": 0
            }
        
        vehicles_used = len(routes)
        utilizations = []
        total_orders = 0
        
        for route in routes:
            util = route["load"] / self.vehicle_capacity if self.vehicle_capacity > 0 else 0.0
            utilizations.append(util)
            for stop in route["stops"]:
                total_orders += len(stop["orders"])
        
        avg_util = sum(utilizations) / len(utilizations) if utilizations else 0.0
        
        # Calculate total possible orders
        total_possible_orders = sum(len(orders) for orders in self.orders_by_dest.values())
        unassigned_orders = total_possible_orders - total_orders
        
        return {
            "vehicles_used": vehicles_used,
            "avg_utilization": avg_util,
            "total_orders_served": total_orders,
            "unassigned_orders": unassigned_orders
        }
    
    def print_solution(self, solution):
        """Print solution details."""
        print("\n" + "="*60)
        print("SOLUTION SUMMARY")
        print("="*60)
        print(f"Total Cost: ${solution['best_cost']:.2f}")
        print(f"Vehicles Used: {solution['vehicles_used']} (of {self.n_vehicles} available)")
        print(f"Average Utilization: {solution['avg_utilization']*100:.1f}%")
        print(f"Total Orders Served: {solution['total_orders_served']}")
        if solution.get('unassigned_orders', 0) > 0:
            print(f"⚠ Unassigned Orders: {solution['unassigned_orders']}")
        print("="*60)
        
        routes = solution.get("best_routes", [])
        for route in routes:
            vid = route["vehicle_id"]
            load = route["load"]
            cost = route["cost"]
            util = (load / self.vehicle_capacity * 100) if self.vehicle_capacity > 0 else 0
            
            print(f"\nVehicle {vid} - Load: {load:.0f} lbs ({util:.1f}%) - Cost: ${cost:.2f}")
            
            for seq, stop in enumerate(route["stops"], start=1):
                dest_name = stop["dest_name"]
                orders = [o["OrderId"] for o in stop["orders"]]
                arrival = stop.get("arrival", "N/A")
                departure = stop.get("departure", "N/A")
                
                if orders:
                    print(f"  {seq}. {dest_name}")
                    print(f"      Orders: {', '.join(str(o) for o in orders)}")
                    print(f"      Arrival: {arrival:.2f}, Departure: {departure:.2f}")
                else:
                    print(f"  {seq}. {dest_name} (Depot)")
        
        print("="*60)
    
    def create_results_dataframe(self, solution):
        """Create a DataFrame with solution results."""
        rows = []
        routes = solution.get("best_routes", [])
        
        for route in routes:
            vid = route["vehicle_id"]
            for seq, stop in enumerate(route["stops"], start=1):
                dest_name = stop["dest_name"]
                dest_idx = stop["dest_idx"]
                orders = stop["orders"]
                arrival = stop.get("arrival")
                departure = stop.get("departure")
                
                orders_str = ", ".join([str(o["OrderId"]) for o in orders])
                
                rows.append({
                    "vehicle_id": vid,
                    "stop_sequence": seq,
                    "destination": dest_name,
                    "dest_index": dest_idx,
                    "orders": orders_str,
                    "num_orders": len(orders),
                    "arrival_time": arrival,
                    "departure_time": departure
                })
        
        return pd.DataFrame(rows)
