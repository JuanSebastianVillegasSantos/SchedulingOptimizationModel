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
        distances_df: pd.DataFrame
    ):
        """
        Initialize ACO solver.
        
        Args:
            model_inputs: Contains destinations, demands, time windows, service times, OrderIds
            model_parameters: Contains ACO params, vehicle capacity, depot location
            distances_df: Contains origin-destination pairs with costs and travel times
        """
        print("\n" + "="*70)
        print("INITIALIZING ANT COLONY OPTIMIZATION SOLVER")
        print("="*70)
        
        self.model_inputs = model_inputs.copy()
        self.model_parameters = model_parameters.copy()
        self.distances_df = distances_df.copy()
        
        # Step 1: Extract parameters
        self._extract_parameters()
        
        # Step 2: Build network (nodes, costs, times)
        self._build_network()
        
        # Step 3: Build orders structure
        self._build_orders()
        
        # Step 4: Initialize pheromones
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
        self.depot = str(params.get('Depot', '')).strip()
        
        # Calculate number of vehicles needed
        total_demand = self.model_inputs['TotalDemandWeight'].sum()
        self.n_vehicles = int(np.ceil(total_demand / self.vehicle_capacity))
        
        print(f"  ✓ Depot: {self.depot}")
        print(f"  ✓ Vehicle capacity: {self.vehicle_capacity} lbs")
        print(f"  ✓ Total demand: {total_demand:.0f} lbs")
        print(f"  ✓ Vehicles needed: {self.n_vehicles}")
        print(f"  ✓ ACO params: {self.n_ants} ants, {self.n_iterations} iterations")
    
    def _build_network(self):
        """Build the network: nodes, cost matrix, time matrix, time windows."""
        print("\n[2/4] Building network...")
        
        # Get all unique locations from model_inputs
        self.customers = list(self.model_inputs['DestCityStateZip'].unique())
        
        # All locations = depot + customers
        self.locations = [self.depot] + [c for c in self.customers if c != self.depot]
        self.n_locations = len(self.locations)
        
        # Create location to index mapping
        self.loc_to_idx = {loc: idx for idx, loc in enumerate(self.locations)}
        self.depot_idx = self.loc_to_idx[self.depot]
        
        # Initialize matrices
        self.cost_matrix = np.full((self.n_locations, self.n_locations), 1e9)
        self.time_matrix = np.full((self.n_locations, self.n_locations), 1e9)
        np.fill_diagonal(self.cost_matrix, 0)
        np.fill_diagonal(self.time_matrix, 0)
        
        # Create keys for distances dataframe matching
        self.distances_df['OriginKey'] = (
            self.distances_df['OriginCity'].astype(str) + ', ' +
            self.distances_df['OriginState'].astype(str) + ' ' +
            self.distances_df['OriginZip'].astype(str)
        ).str.strip()
        
        self.distances_df['DestKey'] = (
            self.distances_df['DestinationCity'].astype(str) + ', ' +
            self.distances_df['DestinationState'].astype(str) + ' ' +
            self.distances_df['DestinationZip'].astype(str)
        ).str.strip()
        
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
                self.time_matrix[i, j] = row.get('travelTime', row['Distance'] / 50.0)
                matched += 1
        
        # Build time windows and service times arrays
        self.time_windows = np.zeros((self.n_locations, 2))  # [a, b]
        self.service_times = np.zeros(self.n_locations)
        self.stop_charges = np.zeros(self.n_locations)
        
        # Set depot defaults
        self.time_windows[self.depot_idx] = [0, 24]
        self.service_times[self.depot_idx] = 0
        self.stop_charges[self.depot_idx] = 0
        
        # Fill from model_inputs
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
        
        print(f"  ✓ Locations: {self.n_locations}")
        print(f"  ✓ Cost/time pairs matched: {matched}")
        print(f"  ✓ Depot index: {self.depot_idx}")
        
        # Check connectivity from depot
        unreachable = []
        for i, loc in enumerate(self.locations):
            if i != self.depot_idx and self.cost_matrix[self.depot_idx, i] >= 1e9:
                unreachable.append(loc)
        
        if unreachable:
            print(f"  ⚠ WARNING: {len(unreachable)} locations unreachable from depot:")
            for loc in unreachable[:5]:
                print(f"      - {loc}")
            if len(unreachable) > 5:
                print(f"      ... and {len(unreachable)-5} more")
    
    def _build_orders(self):
        """Build orders structure - each order is indivisible and assigned to one vehicle."""
        print("\n[3/4] Building orders...")
        
        self.orders = []
        self.orders_by_location = {loc: [] for loc in self.locations}
        
        order_id_counter = 0
        for _, row in self.model_inputs.iterrows():
            location = row['DestCityStateZip']
            
            if location not in self.loc_to_idx:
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
                        'weight': weight_per_order
                    }
                    self.orders.append(order)
                    self.orders_by_location[location].append(order)
                    order_id_counter += 1
            else:
                # Create single order for this location
                order = {
                    'id': f'ORDER_{order_id_counter}',
                    'internal_id': order_id_counter,
                    'location': location,
                    'location_idx': self.loc_to_idx[location],
                    'weight': total_weight
                }
                self.orders.append(order)
                self.orders_by_location[location].append(order)
                order_id_counter += 1
        
        print(f"  ✓ Total orders created: {len(self.orders)}")
        print(f"  ✓ Locations with orders: {sum(1 for orders in self.orders_by_location.values() if len(orders) > 0)}")
    
    def _initialize_pheromones(self):
        """Initialize pheromone matrix."""
        print("\n[4/4] Initializing pheromones...")
        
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
        # Initialize solution structure
        solution = {
            'vehicle_routes': [],
            'order_assignments': {}  # order_id -> vehicle_idx
        }
        
        # Track unassigned orders
        unassigned_orders = list(self.orders)
        
        # Construct routes for each vehicle
        for vehicle_idx in range(self.n_vehicles):
            route = self._construct_vehicle_route(unassigned_orders, vehicle_idx)
            solution['vehicle_routes'].append(route)
            
            # Mark orders as assigned
            for order in route['orders']:
                solution['order_assignments'][order['internal_id']] = vehicle_idx
                if order in unassigned_orders:
                    unassigned_orders.remove(order)
            
            # Stop if all orders assigned
            if len(unassigned_orders) == 0:
                break
        
        return solution
    
    def _construct_vehicle_route(self, available_orders, vehicle_idx):
        """Construct a single vehicle route using ACO."""
        route = {
            'vehicle_id': vehicle_idx,
            'sequence': [self.depot_idx],  # Start at depot
            'orders': [],
            'load': 0,
            'time': self.time_windows[self.depot_idx, 0]  # Start time
        }
        
        current_location = self.depot_idx
        current_time = route['time']
        remaining_capacity = self.vehicle_capacity
        
        # Build route
        while True:
            # Get feasible orders
            candidates = self._get_feasible_orders(
                available_orders,
                current_location,
                current_time,
                remaining_capacity
            )
            
            if not candidates:
                break
            
            # Select next order using ACO
            selected_order = self._select_order(candidates, current_location)
            
            # Add order to route
            route['orders'].append(selected_order)
            route['load'] += selected_order['weight']
            
            # Update location and time
            next_location = selected_order['location_idx']
            
            # Only add to sequence if visiting new location
            if next_location not in route['sequence']:
                route['sequence'].append(next_location)
            
            # Update time: travel + service
            travel_time = self.time_matrix[current_location, next_location]
            arrival_time = current_time + travel_time
            
            # Wait if arriving before time window opens
            start_service = max(arrival_time, self.time_windows[next_location, 0])
            departure_time = start_service + self.service_times[next_location]
            
            current_location = next_location
            current_time = departure_time
            remaining_capacity -= selected_order['weight']
        
        return route
    
    def _get_feasible_orders(self, available_orders, current_location, current_time, remaining_capacity):
        """Get list of feasible orders from current state."""
        feasible = []
        
        for order in available_orders:
            # Check capacity
            if order['weight'] > remaining_capacity:
                continue
            
            dest_idx = order['location_idx']
            
            # Check if location is reachable
            if self.cost_matrix[current_location, dest_idx] >= 1e9:
                continue
            
            # Check time window
            travel_time = self.time_matrix[current_location, dest_idx]
            arrival_time = current_time + travel_time
            
            # Can we arrive before window closes?
            if arrival_time <= self.time_windows[dest_idx, 1]:
                feasible.append(order)
        
        return feasible
    
    def _select_order(self, candidates, current_location):
        """Select order using ACO probability."""
        if len(candidates) == 1:
            return candidates[0]
        
        # Calculate attractiveness for each candidate
        scores = []
        for order in candidates:
            dest_idx = order['location_idx']
            
            # Pheromone component
            tau = self.pheromones[current_location, dest_idx] ** self.alpha
            
            # Heuristic component (prefer closer, cheaper)
            cost = self.cost_matrix[current_location, dest_idx]
            eta = (1.0 / (cost + 1)) ** self.beta
            
            score = tau * eta
            scores.append(score)
        
        # Normalize to probabilities
        total_score = sum(scores)
        if total_score == 0:
            return random.choice(candidates)
        
        probabilities = [s / total_score for s in scores]
        
        # Roulette wheel selection
        r = random.random()
        cumulative = 0
        for idx, prob in enumerate(probabilities):
            cumulative += prob
            if r <= cumulative:
                return candidates[idx]
        
        return candidates[-1]
    
    def _evaluate_solution(self, solution):
        """Calculate total cost of solution."""
        total_cost = 0
        
        for route in solution['vehicle_routes']:
            # Travel costs
            sequence = route['sequence']
            for i in range(len(sequence) - 1):
                from_idx = sequence[i]
                to_idx = sequence[i + 1]
                total_cost += self.cost_matrix[from_idx, to_idx]
            
            # Stop charges (for non-depot stops)
            for loc_idx in sequence:
                if loc_idx != self.depot_idx:
                    total_cost += self.stop_charges[loc_idx]
        
        return total_cost
    
    def _update_pheromones(self, solutions):
        """Update pheromone trails."""
        # Evaporation
        self.pheromones *= (1 - self.evaporation_rate)
        
        # Deposit pheromones
        for solution, cost in solutions:
            if cost >= 1e9 or cost <= 0:
                continue
            
            deposit = self.pheromone_intensity / cost
            
            for route in solution['vehicle_routes']:
                sequence = route['sequence']
                for i in range(len(sequence) - 1):
                    from_idx = sequence[i]
                    to_idx = sequence[i + 1]
                    self.pheromones[from_idx, to_idx] += deposit
                    self.pheromones[to_idx, from_idx] += deposit
    
    def print_solution(self, result):
        """Print solution in readable format."""
        solution = result['best_solution']
        cost = result['best_cost']
        
        print("\n" + "="*70)
        print("SOLUTION")
        print("="*70)
        print(f"Total Cost: ${cost:,.2f}")
        
        total_orders = 0
        total_load = 0
        
        for route in solution['vehicle_routes']:
            if len(route['orders']) == 0:
                continue
            
            vehicle_id = route['vehicle_id']
            load = route['load']
            util = (load / self.vehicle_capacity) * 100
            
            print(f"\nVehicle {vehicle_id + 1}:")
            print(f"  Load: {load:,.0f} lbs ({util:.1f}% utilized)")
            print(f"  Orders: {len(route['orders'])}")
            print(f"  Route:")
            
            for idx in route['sequence']:
                loc_name = self.locations[idx]
                orders_here = [o for o in route['orders'] if o['location_idx'] == idx]
                
                if idx == self.depot_idx:
                    print(f"    → {loc_name} (DEPOT)")
                else:
                    order_ids = [o['id'] for o in orders_here]
                    print(f"    → {loc_name} - Orders: {', '.join(str(x) for x in order_ids)}")
            
            total_orders += len(route['orders'])
            total_load += load
        
        print(f"\nTotal Orders Assigned: {total_orders} of {len(self.orders)}")
        print(f"Total Load: {total_load:,.0f} lbs")
        print("="*70 + "\n")
    
    def create_results_dataframe(self, result):
        """Create dataframe with solution results."""
        solution = result['best_solution']
        
        rows = []
        for route in solution['vehicle_routes']:
            if len(route['orders']) == 0:
                continue
            
            vehicle_id = route['vehicle_id'] + 1
            
            for seq_num, loc_idx in enumerate(route['sequence'], 1):
                loc_name = self.locations[loc_idx]
                orders_here = [o for o in route['orders'] if o['location_idx'] == loc_idx]
                order_ids = [o['id'] for o in orders_here]
                
                rows.append({
                    'vehicle_id': vehicle_id,
                    'sequence': seq_num,
                    'location': loc_name,
                    'orders': ', '.join(str(x) for x in order_ids),
                    'num_orders': len(orders_here)
                })
        
        return pd.DataFrame(rows)
