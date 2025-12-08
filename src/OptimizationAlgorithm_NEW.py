"""
Ant Colony Optimization for Capacitated Vehicle Routing with Time Windows
Matches the CPLEX model structure for MSTL Routing
"""

import numpy as np
import pandas as pd
import random
from typing import List, Dict, Any, Tuple


class CapacitatedTimeWindowACO:
    """
    ACO solver for CVRPTW matching CPLEX model structure.
    Supports whole-order assignment (orders cannot be split).
    """
    
    def __init__(
        self,
        model_inputs: pd.DataFrame,
        model_parameters: pd.DataFrame,
        distances_df: pd.DataFrame,
        depots: List[str],
        late_penalty: float = 100.0
    ):
        """
        Initialize ACO solver.
        
        Args:
            model_inputs: Contains destinations, demands, time windows, service times, OrderIds
            model_parameters: Contains ACO params, vehicle capacity
            distances_df: Contains origin-destination pairs with costs and travel times
            depots: List of depot locations
            late_penalty: Cost penalty for each late arrival
        """
        print("\n" + "="*70)
        print("INITIALIZING ANT COLONY OPTIMIZATION SOLVER")
        print("="*70)
        
        self.model_inputs = model_inputs.copy()
        self.model_parameters = model_parameters.copy()
        self.distances_df = distances_df.copy()
        self.depots = depots
        self.late_penalty = late_penalty
        
        # For backwards compatibility, keep self.depot as the first depot
        self.depot = self.depots[0] if self.depots else ''
        
        # Step 1: Extract parameters
        self._extract_parameters()
        
        # Step 2: Build network (nodes, costs, times)
        self._build_network()
        
        # Step 3: Build orders structure
        self._build_orders()
        
        # Step 4: Calculate vehicles per depot
        self._calculate_vehicles_per_depot()
        
        # Step 5: Initialize pheromones
        self._initialize_pheromones()
        
        print("\n" + "="*70)
        print("INITIALIZATION COMPLETE")
        print("="*70)
        print(f"Locations: {len(self.locations)}")
        print(f"Depot: {self.depot}")
        print(f"Customers: {len(self.customers)}")
        print(f"Total orders: {len(self.orders)}")
        print(f"Vehicles available: {self.n_vehicles}")
        print(f"Vehicle capacity: {self.vehicle_capacity} lbs")
        print(f"Late arrival penalty: ${self.late_penalty}")
        print("="*70 + "\n")
    
    def _extract_parameters(self):
        """Extract all parameters from model_parameters dataframe."""
        print("\n[1/4] Extracting parameters...")
        
        # Create parameter dictionary
        params = dict(zip(
            self.model_parameters['Parameter'].str.strip(),
            self.model_parameters['Value']
        ))
        
        # ACO parameters
        self.n_ants = int(params.get('n_ants', 10))
        self.n_iterations = int(params.get('n_iterations', 100))
        self.alpha = float(params.get('alpha', 1.0))
        self.beta = float(params.get('beta', 2.0))
        self.evaporation_rate = float(params.get('evaporation_rate', 0.5))
        self.pheromone_intensity = float(params.get('pheromone_intensity', 1.0))
        
        # Vehicle parameters
        self.vehicle_capacity = float(params.get('vehicle_capacity', 40000))
        
        # Calculate number of vehicles needed
        total_demand = self.model_inputs['TotalDemandWeight'].sum()
        self.n_vehicles = int(np.ceil(total_demand / self.vehicle_capacity))
        
        print(f"  ✓ Depots: {self.depots}")
        print(f"  ✓ Vehicle capacity: {self.vehicle_capacity} lbs")
        print(f"  ✓ Total demand: {total_demand:.0f} lbs")
        print(f"  ✓ Vehicles needed: {self.n_vehicles}")
        print(f"  ✓ ACO params: {self.n_ants} ants, {self.n_iterations} iterations")
    
    def _build_network(self):
        """Build the network: nodes, cost matrix, time matrix, time windows."""
        print("\n[2/4] Building network...")
        
        # Get all unique locations from model_inputs (excluding depots)
        all_locations_in_inputs = list(self.model_inputs['DestCityStateZip'].unique())
        self.customers = [loc for loc in all_locations_in_inputs if loc not in self.depots]
        
        # All locations = depots first (indices 0, 1, 2, ...) + customers
        self.locations = self.depots + self.customers
        self.n_locations = len(self.locations)
        
        # Create location to index mapping
        self.loc_to_idx = {loc: idx for idx, loc in enumerate(self.locations)}
        
        # Create depot indices mapping
        self.depot_indices = [self.loc_to_idx[d] for d in self.depots]
        
        # DEPRECATED: Keep for backward compatibility
        self.depot = self.depots[0] if self.depots else ''  # Primary depot (DEPRECATED)
        self.depot_idx = self.loc_to_idx[self.depot] if self.depot else 0  # Primary depot index (DEPRECATED)
        
        # Initialize matrices
        self.cost_matrix = np.full((self.n_locations, self.n_locations), 1e9)
        self.time_matrix = np.full((self.n_locations, self.n_locations), 1e9)
        self.distance_matrix = np.full((self.n_locations, self.n_locations), 1e9)
        np.fill_diagonal(self.cost_matrix, 0)
        np.fill_diagonal(self.time_matrix, 0)
        np.fill_diagonal(self.distance_matrix, 0)
        
        # Use existing Origin and Destination columns from distances dataframe
        self.distances_df['OriginKey'] = self.distances_df['Origin'].astype(str).str.strip()
        self.distances_df['DestKey'] = self.distances_df['Destination'].astype(str).str.strip()
        
        # Calculate cost = Distance * LinehaulPerMile
        self.distances_df['Cost'] = (
            self.distances_df['Distance'] * self.distances_df['LinehaulPerMile']
        )
        
        # Fill matrices from distances data
        matched = 0
        for _, row in self.distances_df.iterrows():
            orig = row['OriginKey']
            dest = row['DestKey']
            
            if orig in self.loc_to_idx and dest in self.loc_to_idx:
                i = self.loc_to_idx[orig]
                j = self.loc_to_idx[dest]
                self.cost_matrix[i, j] = row['Cost']
                self.distance_matrix[i, j] = row['Distance']
                self.time_matrix[i, j] = row.get('travelTime', row['Distance'] / 50.0)
                matched += 1
        
        # Build time windows and service times arrays
        self.time_windows = np.zeros((self.n_locations, 2))  # [a, b]
        self.service_times = np.zeros(self.n_locations)
        self.stop_charges = np.zeros(self.n_locations)
        
        # Fill from model_inputs (including all depots)
        depots_found = set()
        for _, row in self.model_inputs.iterrows():
            loc = row['DestCityStateZip']
            if loc in self.loc_to_idx:
                idx = self.loc_to_idx[loc]
                self.time_windows[idx] = [
                    row.get('a', 0) if not pd.isna(row.get('a')) else 0,
                    row.get('b', 24) if not pd.isna(row.get('b')) else 24
                ]
                self.service_times[idx] = row.get('ServiceTimes', 1.0) if not pd.isna(row.get('ServiceTimes')) else 1.0
                self.stop_charges[idx] = row.get('Stop Charge', 0) if not pd.isna(row.get('Stop Charge')) else 0
                
                if loc in self.depots:
                    depots_found.add(loc)
        
        # Validate all depots exist in model_inputs
        missing_depots = set(self.depots) - depots_found
        if missing_depots:
            raise ValueError(f"Depot location(s) {missing_depots} not found in model_inputs. Check that depot locations match DestCityStateZip format exactly.")
        
        print(f"  ✓ Locations: {self.n_locations}")
        print(f"  ✓ Depots: {len(self.depots)}")
        print(f"  ✓ Customers: {len(self.customers)}")
        print(f"  ✓ Cost/time pairs matched: {matched}")
        print(f"  ✓ Depot indices: {self.depot_indices}")
        
        # Check connectivity from each depot to its customers
        for depot_idx, depot_loc in zip(self.depot_indices, self.depots):
            unreachable = []
            for i, loc in enumerate(self.locations):
                # Skip if it's a depot (don't check depot-to-depot connectivity here)
                if i in self.depot_indices:
                    continue
                # Check if customer is reachable from this depot
                if self.cost_matrix[depot_idx, i] >= 1e10:
                    unreachable.append(loc)
            
            if unreachable:
                print(f"  ⚠ WARNING: {len(unreachable)} locations unreachable from depot '{depot_loc}'")
    
    def _build_orders(self):
        """Build orders structure - each order is indivisible and assigned to one vehicle."""
        print("\n[3/4] Building orders...")
        
        self.orders = []
        self.orders_by_location = {loc: [] for loc in self.locations}
        self.orders_by_depot = {depot: [] for depot in self.depots}
        
        order_id_counter = 0
        for _, row in self.model_inputs.iterrows():
            location = row['DestCityStateZip']
            
            if location not in self.loc_to_idx:
                continue
            
            # Extract origin depot from model_inputs
            origin_depot = row.get('OrigCityStateZip', None)
            
            # Skip depot rows (they don't have orders)
            if location in self.depots:
                continue
            
            # Validate origin depot
            if origin_depot is None or origin_depot not in self.depots:
                print(f"  ⚠ WARNING: Order at location '{location}' has invalid origin depot '{origin_depot}'. Skipping.")
                continue
            
            # Get order IDs for this location
            order_ids = row.get('OrderIds', [])
            if not isinstance(order_ids, list):
                if isinstance(order_ids, str):
                    order_ids = [oid.strip() for oid in order_ids.split(',') if oid.strip()]
                else:
                    order_ids = []
            
            total_weight = row.get('TotalDemandWeight', 0)
            
            if len(order_ids) > 0:
                # Split weight equally among orders
                weight_per_order = total_weight / len(order_ids)
                
                for oid in order_ids:
                    order = {
                        'id': oid,
                        'internal_id': order_id_counter,
                        'location': location,
                        'location_idx': self.loc_to_idx[location],
                        'weight': weight_per_order,
                        'origin_depot': origin_depot,
                        'origin_depot_idx': self.loc_to_idx[origin_depot]
                    }
                    self.orders.append(order)
                    self.orders_by_location[location].append(order)
                    self.orders_by_depot[origin_depot].append(order)
                    order_id_counter += 1
            else:
                # Create single order for this location
                order = {
                    'id': f'ORDER_{order_id_counter}',
                    'internal_id': order_id_counter,
                    'location': location,
                    'location_idx': self.loc_to_idx[location],
                    'weight': total_weight,
                    'origin_depot': origin_depot,
                    'origin_depot_idx': self.loc_to_idx[origin_depot]
                }
                self.orders.append(order)
                self.orders_by_location[location].append(order)
                self.orders_by_depot[origin_depot].append(order)
                order_id_counter += 1
        
        print(f"  ✓ Total orders created: {len(self.orders)}")
        print(f"  ✓ Locations with orders: {sum(1 for orders in self.orders_by_location.values() if len(orders) > 0)}")
        
        # Print orders per depot
        for depot in self.depots:
            depot_order_count = len(self.orders_by_depot[depot])
            depot_weight = sum(o['weight'] for o in self.orders_by_depot[depot])
            print(f"  ✓ Depot '{depot}': {depot_order_count} orders, {depot_weight:,.0f} lbs total weight")
    
    def _calculate_vehicles_per_depot(self):
        """Calculate demand and required vehicles for each depot."""
        print("\n[3.5/4] Calculating vehicles per depot...")
        
        # Calculate demand per depot
        self.depot_demands = {}
        for depot in self.depots:
            depot_orders = [o for o in self.orders if o['origin_depot'] == depot]
            total_demand = sum(o['weight'] for o in depot_orders)
            self.depot_demands[depot] = total_demand
        
        # Calculate vehicles per depot
        self.vehicles_per_depot = {}
        for depot, demand in self.depot_demands.items():
            n_vehicles = int(np.ceil(demand / self.vehicle_capacity))
            self.vehicles_per_depot[depot] = n_vehicles
        
        # Calculate total vehicles
        self.n_vehicles = sum(self.vehicles_per_depot.values())
        
        print(f"  ✓ Total vehicles needed: {self.n_vehicles}")
        for depot in self.depots:
            print(f"  ✓ Depot '{depot}': {self.vehicles_per_depot[depot]} vehicles, {self.depot_demands[depot]:,.0f} lbs demand")
    
    def _initialize_pheromones(self):
        """Initialize pheromone matrix."""
        print("\n[5/5] Initializing pheromones...")
        
        self.pheromones = np.ones((self.n_locations, self.n_locations)) * self.pheromone_intensity
        
        print(f"  ✓ Pheromone matrix: {self.n_locations}x{self.n_locations}")
    
    def run(self):
        """Run ACO optimization."""
        print("\n" + "="*70)
        print("STARTING OPTIMIZATION")
        print("="*70)
        
        best_solution = None
        best_cost = float('inf')
        history = []
        
        for iteration in range(self.n_iterations):
            iteration_solutions = []
            
            # Each ant constructs a solution
            for ant in range(self.n_ants):
                solution = self._construct_solution()
                cost = self._evaluate_solution(solution)
                iteration_solutions.append((solution, cost))
                
                if cost < best_cost:
                    best_cost = cost
                    best_solution = solution
            
            # Update pheromones
            self._update_pheromones(iteration_solutions)
            
            history.append(best_cost)
            
            if (iteration + 1) % 10 == 0:
                print(f"Iteration {iteration + 1}/{self.n_iterations} - Best cost: ${best_cost:,.2f}")
        
        print("\n" + "="*70)
        print(f"OPTIMIZATION COMPLETE - Best cost: ${best_cost:,.2f}")
        print("="*70 + "\n")
        
        return {
            'best_solution': best_solution,
            'best_cost': best_cost,
            'history': history
        }
    
    def _construct_solution(self):
        """Construct a solution - assign all orders to vehicles."""
        # Partition orders by depot FIRST
        remaining_orders_by_depot = {
            depot: set(o['internal_id']
                      for o in self.orders
                      if o['origin_depot'] == depot)
            for depot in self.depots
        }
        
        routes = []
        total_cost = 0.0
        vehicle_counter = 0
        
        # Construct routes per depot
        for depot in self.depots:
            depot_idx = self.loc_to_idx[depot]
            remaining_orders = remaining_orders_by_depot[depot]
            n_depot_vehicles = self.vehicles_per_depot[depot]
            
            for i in range(n_depot_vehicles):
                route = self._construct_vehicle_route(
                    remaining_orders,
                    vehicle_counter,
                    depot_idx  # NEW PARAMETER
                )
                
                # Only add route if it has orders (don't use empty vehicles)
                if len(route['orders']) > 0:
                    route['depot'] = depot  # Mark route's depot
                    routes.append(route)
                    # Total cost = linehaul cost + stop charges
                    total_cost += route['linehaul_cost'] + route['stop_charges'] + route.get('late_cost', 0.0)
                    vehicle_counter += 1
                
                # Stop if all orders from this depot are assigned
                if len(remaining_orders) == 0:
                    break
        
        return {'vehicle_routes': routes, 'total_cost': total_cost}
    
    def _construct_vehicle_route(self, remaining_order_ids, vehicle_idx, depot_idx):
        """Construct a single vehicle route using ACO.
        
        Args:
            remaining_order_ids: Set of internal_ids of unassigned orders from this depot
            vehicle_idx: Global vehicle counter for labeling
            depot_idx: Index of the depot this vehicle operates from
        """
        route = {
            'vehicle_id': vehicle_idx,
            'stops': [],
            'stop_details': [],  # To store detailed info for each stop
            'orders': [],
            'load': 0.0,
            'distance': 0.0,
            'linehaul_cost': 0.0,
            'stop_charges': 0.0,
            'late_cost': 0.0,
            'total_lateness': 0.0,
            'num_late_stops': 0,
            'last_lateness': 0.0,
            'load_factor': 0.0,
            'load_distance_product': 0.0  # Sum of (load_transported × distance) for each leg
        }
        
        current_idx = depot_idx
        current_time = self.time_windows[depot_idx, 0]
        remaining_capacity = self.vehicle_capacity
        
        # Track orders assigned in this route
        assigned_in_route = set()
        visited_locations = set()  # Track unique locations for stop charges
        
        # Debug: Track why orders are rejected
        debug_first_iteration = len(assigned_in_route) == 0
        
        # Build route
        while True:
            # Build candidate list - only consider orders still in pool AND not yet in this route
            candidates = []
            rejected_reasons = {'not_in_pool': 0, 'in_route': 0, 'wrong_depot': 0, 'is_depot': 0, 
                              'unreachable': 0, 'capacity': 0, 'time_window': 0}
            
            for order in self.orders:
                # Skip if already assigned globally or in this route
                if order['internal_id'] not in remaining_order_ids:
                    rejected_reasons['not_in_pool'] += 1
                    continue
                if order['internal_id'] in assigned_in_route:
                    rejected_reasons['in_route'] += 1
                    continue
                
                # Skip if order is not from this depot
                if order['origin_depot_idx'] != depot_idx:
                    rejected_reasons['wrong_depot'] += 1
                    continue
                
                dest_idx = order['location_idx']
                
                # Skip all depot locations
                if dest_idx in self.depot_indices:
                    rejected_reasons['is_depot'] += 1
                    continue
                
                # Check reachability
                travel_cost = self.cost_matrix[current_idx, dest_idx]
                if travel_cost >= 1e9:
                    rejected_reasons['unreachable'] += 1
                    continue
                
                # Check capacity
                if order['weight'] > remaining_capacity:
                    rejected_reasons['capacity'] += 1
                    continue
                
                # Check time window (do not reject late arrivals here)
                travel_time = self.time_matrix[current_idx, dest_idx]
                arrival = current_time + travel_time
                window_end = self.time_windows[dest_idx, 1]

                # Append candidate regardless of lateness; lateness will be penalized when added to route
                candidates.append((order, dest_idx, travel_cost, arrival))
            
            # # Debug output - show timing details for this iteration
            # print(f"\n  [DEBUG] Vehicle {vehicle_idx + 1}, Iteration {len(assigned_in_route) + 1}, Depot {self.locations[depot_idx]}:")
            # print(f"    Remaining orders in pool: {len(remaining_order_ids)}")
            # print(f"    Orders assigned in this route so far: {len(assigned_in_route)}")
            # if assigned_in_route:
            #     assigned_order_ids = [o['id'] for o in self.orders if o['internal_id'] in assigned_in_route]
            #     print(f"    Assigned order IDs: {assigned_order_ids}")
            # print(f"    Candidates found: {len(candidates)}")
            # print(f"    Rejection reasons: {rejected_reasons}")
            # print(f"    Remaining capacity: {remaining_capacity:.0f} lbs")
            # print(f"    Current time (start of iteration): {current_time:.2f}")
            # print(f"    Current location: {self.locations[current_idx]}")

            # # Print detailed timing for each candidate
            # if candidates:
            #     print(f"    Candidates timing details:")
            #     for idx, (order, dest_idx, travel_cost, arrival) in enumerate(candidates, start=1):
            #         travel_time = arrival - current_time
            #         window_start = self.time_windows[dest_idx, 0]
            #         window_end = self.time_windows[dest_idx, 1]
            #         service_time = self.service_times[dest_idx]
            #         # Do not wait for window start; arrival_time is raw arrival
            #         arrival_time = arrival
            #         departure_time = arrival_time + service_time
            #         lateness = max(0.0, arrival - window_end)
            #         print(f"      {idx}. Order {order['id']} -> {self.locations[dest_idx]}: travel_time={travel_time:.2f}, arrival={arrival:.2f}, window=[{window_start:.2f},{window_end:.2f}], lateness={lateness:.2f}, arrival_time={arrival_time:.2f}, service_time={service_time:.2f}, departure={departure_time:.2f}")
            # else:
            #     # Show time window rejections details when there are no candidates
            #     if rejected_reasons['time_window'] > 0:
            #         print(f"    Time window rejections details:")
            #         for order in self.orders:
            #             if order['internal_id'] not in remaining_order_ids:
            #                 continue
            #             if order['internal_id'] in assigned_in_route:
            #                 continue
            #             if order['origin_depot_idx'] != depot_idx:
            #                 continue

            #             dest_idx = order['location_idx']
            #             if dest_idx in self.depot_indices:
            #                 continue

            #             travel_cost = self.cost_matrix[current_idx, dest_idx]
            #             if travel_cost >= 1e9:
            #                 continue

            #             if order['weight'] > remaining_capacity:
            #                 continue

            #             travel_time = self.time_matrix[current_idx, dest_idx]
            #             arrival = current_time + travel_time
            #             window_start = self.time_windows[dest_idx, 0]
            #             window_end = self.time_windows[dest_idx, 1]
            #             service_time = self.service_times[dest_idx]
            #             # Do not wait for window start; arrival_time is raw arrival
            #             arrival_time = arrival
            #             departure_time = arrival_time + service_time

            #             if arrival > window_end:
            #                 print(f"      Order {order['id']} to {order['location']}: travel_time={travel_time:.2f}, arrival={arrival:.2f}, window=[{window_start:.2f}, {window_end:.2f}], arrival_time={arrival_time:.2f}, service_time={service_time:.2f}, departure={departure_time:.2f}")
            
            if not candidates:
                # print(f"    >>> NO CANDIDATES - Breaking route construction")
                break
            
            # Score with pheromone and heuristic
            scores = []
            for order, dest_idx, travel_cost, arrival in candidates:
                tau = self.pheromones[current_idx, dest_idx] ** self.alpha
                eta = (1.0 / (travel_cost + 1.0)) ** self.beta
                scores.append(tau * eta)
            
            total_score = sum(scores)
            if total_score <= 0:
                choice = random.randrange(len(candidates))
            else:
                probs = [s / total_score for s in scores]
                r = random.random()
                cum = 0.0
                choice = 0
                for idx, p in enumerate(probs):
                    cum += p
                    if r <= cum:
                        choice = idx
                        break
            
            order, dest_idx, travel_cost, arrival = candidates[choice]

            # # Print selection timing details for the chosen candidate
            # travel_time = arrival - current_time
            # window_start = self.time_windows[dest_idx, 0]
            # window_end = self.time_windows[dest_idx, 1]
            # service_time = self.service_times[dest_idx]
            # # Do not wait for window start; arrival_time is raw arrival
            # arrival_time = arrival
            # departure_time = arrival_time + service_time
            # lateness = max(0.0, arrival - window_end)
            # print(f"    Selected Order {order['id']} -> {self.locations[dest_idx]}: travel_time={travel_time:.2f}, arrival={arrival:.2f}, window=[{window_start:.2f},{window_end:.2f}], lateness={lateness:.2f}, arrival_time={arrival_time:.2f}, service_time={service_time:.2f}, departure={departure_time:.2f}")
            
            # Calculate distance for this leg
            leg_distance = self.distance_matrix[current_idx, dest_idx]
            
            # Calculate lateness and penalty for this stop
            stop_late_cost = 0.0
            window_end = self.time_windows[dest_idx, 1]
            lateness = max(0.0, arrival - window_end)
            if lateness > 0:
                stop_late_cost = self.late_penalty

            # Calculate stop charge for this stop
            stop_charge = 0.0
            if dest_idx not in visited_locations:
                stop_charge = self.stop_charges[dest_idx]

            # Add order to route and update totals
            route['orders'].append(order)
            route['load'] += order['weight']
            route['linehaul_cost'] += travel_cost
            route['distance'] += leg_distance
            route['late_cost'] += stop_late_cost
            route['stop_charges'] += stop_charge
            
            if lateness > 0:
                route['num_late_stops'] += 1
                route['total_lateness'] += lateness
                route['last_lateness'] = lateness

            # Add detailed stop info for results export
            route['stop_details'].append({
                'order': order,
                'dest_idx': dest_idx,
                'linehaul_cost': travel_cost,
                'stop_charge': stop_charge,
                'late_cost': stop_late_cost,
                'leg_distance': leg_distance,
                'prev_idx': current_idx
            })
            
            # Remove from global pool and mark in this route
            assigned_in_route.add(order['internal_id'])
            remaining_order_ids.remove(order['internal_id'])  # CRITICAL: Remove from global pool
            
            # Add to visited locations for stop charge tracking
            if dest_idx not in visited_locations:
                visited_locations.add(dest_idx)
            
            # Update state - do NOT wait for window start (no stalling)
            arrival_time = arrival
            service_time = self.service_times[dest_idx]
            departure_time = arrival_time + service_time

            current_idx = dest_idx
            current_time = departure_time
            remaining_capacity -= order['weight']
        
        # Calculate load factor: sum(load_transported × distance) / (capacity × total_distance)
        # Need to recalculate by traversing the route with proper load_transported values
        if route['distance'] > 0 and len(route['orders']) > 0:
            total_route_load = route['load']
            current_load = total_route_load
            load_distance_sum = 0.0
            current_pos = depot_idx
            
            # Group orders by location to match delivery sequence
            orders_by_loc = {}
            for order in route['orders']:
                loc_idx = order['location_idx']
                if loc_idx not in orders_by_loc:
                    orders_by_loc[loc_idx] = []
                orders_by_loc[loc_idx].append(order)
            
            # Calculate load_distance_product for each leg
            for loc_idx, orders_at_loc in orders_by_loc.items():
                leg_distance = self.distance_matrix[current_pos, loc_idx]
                load_distance_sum += current_load * leg_distance
                
                # Reduce load after delivery
                load_delivered = sum(o['weight'] for o in orders_at_loc)
                current_load -= load_delivered
                current_pos = loc_idx
            
            route['load_distance_product'] = load_distance_sum
            route['load_factor'] = load_distance_sum / (self.vehicle_capacity * route['distance'])
        else:
            route['load_factor'] = 0.0
        
        return route
    
    def _evaluate_solution(self, solution):
        """Calculate total cost of solution."""
        return solution.get('total_cost', 0.0)
    
    def _update_pheromones(self, solutions):
        """Update pheromone trails."""
        # Evaporation
        self.pheromones *= (1.0 - self.evaporation_rate)
        
        # Deposit pheromones based on solution quality
        for solution, cost in solutions:
            if cost >= 1e9 or cost <= 0:
                continue
            
            deposit = self.pheromone_intensity / cost
            
            for route in solution['vehicle_routes']:
                # Build edge sequence from orders
                # Get depot for this route
                route_depot = route.get('depot', self.depots[0])
                depot_idx = self.loc_to_idx[route_depot]
                current = depot_idx
                for order in route['orders']:
                    next_idx = order['location_idx']
                    self.pheromones[current, next_idx] += deposit
                    self.pheromones[next_idx, current] += deposit
                    current = next_idx
    
    def print_solution(self, result):
        """Print solution in readable format."""
        solution = result['best_solution']
        cost = result['best_cost']
        
        print("\n" + "="*70)
        print("SOLUTION")
        print("="*70)
        print(f"Total Cost: ${cost:,.2f}")
        print(f"Vehicles Used: {len(solution['vehicle_routes'])} of {self.n_vehicles} available")
        
        # Group routes by depot
        routes_by_depot = {}
        for route in solution['vehicle_routes']:
            depot = route.get('depot', self.depots[0])
            if depot not in routes_by_depot:
                routes_by_depot[depot] = []
            routes_by_depot[depot].append(route)
        
        total_orders = 0
        total_load = 0
        all_assigned_ids = set()
        
        # Print routes grouped by depot
        for depot, depot_routes in routes_by_depot.items():
            print(f"\n{'='*70}")
            print(f"DEPOT: {depot}")
            print(f"{'='*70}")
            print(f"Vehicles Used: {len(depot_routes)} of {self.vehicles_per_depot[depot]} available")
            
            depot_orders = 0
            depot_load = 0.0
            depot_distance = 0.0
            depot_linehaul = 0.0
            depot_stops = 0.0
            
            for route in depot_routes:
                if len(route['orders']) == 0:
                    continue
                
                vehicle_id = route['vehicle_id']
                load = route['load']
                util = (load / self.vehicle_capacity) * 100
                
                print(f"\nVehicle {vehicle_id + 1}:")
                print(f"  Load: {load:,.0f} lbs ({util:.1f}% utilized)")
                print(f"  Orders: {len(route['orders'])}")
                print(f"  Distance: {route['distance']:,.2f} miles")
                print(f"  Load Factor: {route['load_factor']:.4f}")
                print(f"  Linehaul Cost: ${route['linehaul_cost']:,.2f}")
                print(f"  Stop Charges: ${route['stop_charges']:,.2f}")
                print(f"  Late Cost: ${route.get('late_cost', 0.0):,.2f}")
                print(f"  Total Route Cost: ${route['linehaul_cost'] + route['stop_charges'] + route.get('late_cost', 0.0):,.2f}")
                print(f"  Last Lateness (arrival - window_end): {route.get('last_lateness', 0.0):.2f}")
                print(f"  Route:")
                
                # Check for duplicates within this route
                route_order_ids = [o['internal_id'] for o in route['orders']]
                duplicates_in_route = len(route_order_ids) - len(set(route_order_ids))
                if duplicates_in_route > 0:
                    print(f"  ⚠ WARNING: {duplicates_in_route} duplicate orders in this route!")
                
                # Group orders by location
                orders_by_loc = {}
                for order in route['orders']:
                    loc_idx = order['location_idx']
                    if loc_idx not in orders_by_loc:
                        orders_by_loc[loc_idx] = []
                    orders_by_loc[loc_idx].append(order)
                    all_assigned_ids.add(order['internal_id'])
                
                # Print depot start
                print(f"    → {depot} (DEPOT)")
                
                # Print each customer stop
                for loc_idx, orders in orders_by_loc.items():
                    loc_name = self.locations[loc_idx]
                    order_ids = [o['id'] for o in orders]
                    print(f"    → {loc_name} - Orders: {', '.join(str(x) for x in order_ids)}")
                
                # Update depot totals
                depot_orders += len(route['orders'])
                depot_load += load
                depot_distance += route['distance']
                depot_linehaul += route['linehaul_cost']
                depot_stops += route['stop_charges']
                
                # Update global totals
                total_orders += len(route['orders'])
                total_load += load
            
            # Print depot summary
            if len(depot_routes) > 0:
                depot_utilizations = [(r['load'] / self.vehicle_capacity) * 100 for r in depot_routes if len(r['orders']) > 0]
                depot_avg_util = sum(depot_utilizations) / len(depot_utilizations) if depot_utilizations else 0.0
                depot_load_factors = [r['load_factor'] for r in depot_routes if len(r['orders']) > 0]
                depot_avg_lf = sum(depot_load_factors) / len(depot_load_factors) if depot_load_factors else 0.0
                
                print(f"\n{'-'*70}")
                print(f"Depot {depot} Summary:")
                print(f"  Orders: {depot_orders}")
                print(f"  Load: {depot_load:,.0f} lbs")
                print(f"  Average Utilization: {depot_avg_util:.1f}%")
                print(f"  Average Load Factor: {depot_avg_lf:.4f}")
                print(f"  Distance: {depot_distance:,.2f} miles")
                print(f"  Linehaul Cost: ${depot_linehaul:,.2f}")
                print(f"  Stop Charges: ${depot_stops:,.2f}")
                print(f"  Total Depot Cost: ${depot_linehaul + depot_stops:,.2f}")
                print(f"{'-'*70}")
        
        # Check for cross-vehicle duplicates
        unique_assigned = len(all_assigned_ids)
        if total_orders != unique_assigned:
            print(f"\n⚠ WARNING: {total_orders - unique_assigned} orders assigned multiple times across vehicles!")
        
        # Calculate totals
        total_distance = sum(r['distance'] for r in solution['vehicle_routes'])
        total_linehaul = sum(r['linehaul_cost'] for r in solution['vehicle_routes'])
        total_stops = sum(r['stop_charges'] for r in solution['vehicle_routes'])
        
        # Calculate average utilization and load factor
        if len(solution['vehicle_routes']) > 0:
            utilizations = [(r['load'] / self.vehicle_capacity) * 100 for r in solution['vehicle_routes']]
            avg_utilization = sum(utilizations) / len(utilizations)
            avg_load_factor = sum(r['load_factor'] for r in solution['vehicle_routes']) / len(solution['vehicle_routes'])
        else:
            avg_utilization = 0.0
            avg_load_factor = 0.0
        
        print(f"\n{'='*70}")
        print("OVERALL SUMMARY")
        print(f"{'='*70}")
        print(f"Total Orders Assigned: {total_orders} (Unique: {unique_assigned}) of {len(self.orders)}")
        print(f"Total Load: {total_load:,.0f} lbs")
        print(f"Average Utilization: {avg_utilization:.1f}%")
        print(f"Average Load Factor: {avg_load_factor:.4f}")
        print(f"Total Distance: {total_distance:,.2f} miles")
        print(f"Total Linehaul Cost: ${total_linehaul:,.2f}")
        print(f"Total Stop Charges: ${total_stops:,.2f}")
        print(f"Grand Total Cost: ${cost:,.2f}")
        print("="*70 + "\n")
    
    def create_results_dataframe(self, result):
        """Create dataframe with solution results."""
        solution = result['best_solution']
        
        rows = []
        for route in solution['vehicle_routes']:
            if len(route['orders']) == 0:
                continue
            
            vehicle_id = route['vehicle_id'] + 1
            route_depot = route.get('depot', self.depots[0])
            
            # Calculate total load for this route to track load transported
            total_route_load = sum(o['weight'] for o in route['orders'])
            current_load = total_route_load
            
            # Add depot as the first stop in the results
            rows.append({
                'vehicle_id': vehicle_id,
                'depot': route_depot,
                'sequence': 1,
                'location': route_depot,
                'orders': '',
                'num_orders': 0,
                'load_demanded': 0.0,
                'load_transported': current_load,
                'distance_traveled': 0.0,
                'cost_per_mile': 0.0,
                'linehaul_cost': 0.0,
                'stop_cost': 0.0,
                'late_cost': 0.0,
                'total_leg_cost': 0.0
            })
            
            # Process each stop from the detailed list
            for seq_num, stop_detail in enumerate(route['stop_details'], start=2):
                order = stop_detail['order']
                loc_idx = stop_detail['dest_idx']
                loc_name = self.locations[loc_idx]
                
                # Get cost per mile from distances dataframe
                cost_per_mile = 0.0
                orig_key = self.locations[stop_detail['prev_idx']]
                dest_key = loc_name
                mask = (self.distances_df['OriginKey'] == orig_key) & (self.distances_df['DestKey'] == dest_key)
                if mask.any():
                    cost_per_mile = self.distances_df.loc[mask, 'LinehaulPerMile'].iloc[0]
                
                # Get costs for this leg
                linehaul_cost = stop_detail['linehaul_cost']
                stop_cost = stop_detail['stop_charge']
                late_cost = stop_detail['late_cost']
                total_leg_cost = linehaul_cost + stop_cost + late_cost
                
                rows.append({
                    'vehicle_id': vehicle_id,
                    'depot': route_depot,
                    'sequence': seq_num,
                    'location': loc_name,
                    'orders': str(order['id']),
                    'num_orders': 1,
                    'load_demanded': order['weight'],
                    'load_transported': current_load,
                    'distance_traveled': stop_detail['leg_distance'],
                    'cost_per_mile': cost_per_mile,
                    'linehaul_cost': linehaul_cost,
                    'stop_cost': stop_cost,
                    'late_cost': late_cost,
                    'total_leg_cost': total_leg_cost
                })
                
                # Reduce load after delivery for the next leg
                current_load -= order['weight']
        
        # Consolidate rows by location since multiple orders can go to the same place
        if not rows:
            return pd.DataFrame()

        final_df = pd.DataFrame(rows)
        
        # Group by vehicle, sequence, and location to merge orders for the same stop
        agg_functions = {
            'depot': 'first',
            'orders': lambda x: ', '.join(x),
            'num_orders': 'sum',
            'load_demanded': 'sum',
            'load_transported': 'first', # Load is the same for all orders on the same leg
            'distance_traveled': 'first',
            'cost_per_mile': 'first',
            'linehaul_cost': 'first',
            'stop_cost': 'first',
            'late_cost': 'sum', # Sum late costs if multiple late orders go to same stop
            'total_leg_cost': 'sum'
        }
        
        # Correctly sum total_leg_cost after grouping
        grouped_df = final_df.groupby(['vehicle_id', 'sequence', 'location']).agg(agg_functions).reset_index()
        grouped_df['total_leg_cost'] = grouped_df['linehaul_cost'] + grouped_df['stop_cost'] + grouped_df['late_cost']

        return grouped_df.sort_values(['vehicle_id', 'sequence']).reset_index(drop=True)
