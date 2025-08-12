"""
Email A/B Testing Service
Advanced A/B testing with statistical significance and ML optimization
"""

import asyncio
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import scipy.stats as stats
from sklearn.ensemble import RandomForestRegressor
import pandas as pd
from loguru import logger
import json
import uuid

from services.ai_content_service import AIContentService
from core.config import settings


class EmailABTestingService:
    """Advanced A/B testing service with ML-powered optimization."""
    
    def __init__(self):
        self.ai_service = AIContentService()
        
        # Test configuration
        self.test_types = {
            "subject_line": {
                "name": "Subject Line Test",
                "metrics": ["open_rate", "click_rate"],
                "min_sample_size": 100,
                "confidence_level": 0.95
            },
            "content": {
                "name": "Content Test",
                "metrics": ["click_rate", "conversion_rate"],
                "min_sample_size": 200,
                "confidence_level": 0.95
            },
            "cta": {
                "name": "Call-to-Action Test",
                "metrics": ["click_rate", "conversion_rate"],
                "min_sample_size": 150,
                "confidence_level": 0.95
            },
            "send_time": {
                "name": "Send Time Test",
                "metrics": ["open_rate", "click_rate"],
                "min_sample_size": 200,
                "confidence_level": 0.95
            },
            "from_name": {
                "name": "From Name Test",
                "metrics": ["open_rate", "unsubscribe_rate"],
                "min_sample_size": 150,
                "confidence_level": 0.95
            },
            "design": {
                "name": "Design/Layout Test",
                "metrics": ["click_rate", "engagement_time"],
                "min_sample_size": 200,
                "confidence_level": 0.95
            },
            "personalization": {
                "name": "Personalization Level Test",
                "metrics": ["open_rate", "conversion_rate"],
                "min_sample_size": 250,
                "confidence_level": 0.95
            }
        }
        
        # Multi-armed bandit settings
        self.bandit_algorithms = {
            "epsilon_greedy": {"epsilon": 0.1},
            "thompson_sampling": {"alpha": 1, "beta": 1},
            "ucb": {"c": 2}  # Upper Confidence Bound
        }
    
    async def create_ab_test(
        self,
        campaign_id: str,
        test_type: str,
        variants: List[Dict[str, Any]],
        test_config: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Create a new A/B test for an email campaign."""
        test_id = str(uuid.uuid4())
        
        # Validate test type
        if test_type not in self.test_types:
            raise ValueError(f"Invalid test type: {test_type}")
        
        # Default configuration
        default_config = {
            "split_type": "even",  # even, weighted, dynamic
            "test_duration_hours": 24,
            "min_sample_size": self.test_types[test_type]["min_sample_size"],
            "confidence_level": self.test_types[test_type]["confidence_level"],
            "auto_select_winner": True,
            "algorithm": "thompson_sampling"  # For dynamic allocation
        }
        
        if test_config:
            default_config.update(test_config)
        
        # Generate variant IDs
        for i, variant in enumerate(variants):
            variant["id"] = str(uuid.uuid4())
            variant["name"] = variant.get("name", f"Variant {chr(65 + i)}")  # A, B, C...
            variant["allocation"] = 1 / len(variants) if default_config["split_type"] == "even" else variant.get("allocation", 0)
        
        test = {
            "id": test_id,
            "campaign_id": campaign_id,
            "test_type": test_type,
            "variants": variants,
            "config": default_config,
            "status": "draft",
            "created_at": datetime.now().isoformat(),
            "metrics": {
                "total_sent": 0,
                "variants_performance": {}
            }
        }
        
        # Initialize variant metrics
        for variant in variants:
            test["metrics"]["variants_performance"][variant["id"]] = {
                "sent": 0,
                "opens": 0,
                "clicks": 0,
                "conversions": 0,
                "unsubscribes": 0,
                "bounces": 0,
                "revenue": 0.0
            }
        
        return test
    
    async def generate_test_variants(
        self,
        base_content: Dict[str, Any],
        test_type: str,
        num_variants: int = 2,
        optimization_goal: str = "click_rate"
    ) -> List[Dict[str, Any]]:
        """Use AI to generate test variants."""
        variants = []
        
        if test_type == "subject_line":
            variants = await self._generate_subject_line_variants(
                base_content, num_variants, optimization_goal
            )
        elif test_type == "content":
            variants = await self._generate_content_variants(
                base_content, num_variants, optimization_goal
            )
        elif test_type == "cta":
            variants = await self._generate_cta_variants(
                base_content, num_variants, optimization_goal
            )
        elif test_type == "send_time":
            variants = self._generate_send_time_variants(num_variants)
        elif test_type == "from_name":
            variants = await self._generate_from_name_variants(
                base_content, num_variants
            )
        elif test_type == "design":
            variants = await self._generate_design_variants(
                base_content, num_variants
            )
        elif test_type == "personalization":
            variants = await self._generate_personalization_variants(
                base_content, num_variants
            )
        
        return variants
    
    async def start_test(
        self,
        test_id: str,
        recipient_list: List[str]
    ) -> Dict[str, Any]:
        """Start an A/B test."""
        # Get test configuration (would fetch from database)
        test = self._get_test(test_id)  # Mock
        
        # Validate sample size
        if len(recipient_list) < test["config"]["min_sample_size"]:
            return {
                "error": "Insufficient recipients for statistical significance",
                "required": test["config"]["min_sample_size"],
                "provided": len(recipient_list)
            }
        
        # Allocate recipients to variants
        allocations = self._allocate_recipients(
            recipient_list,
            test["variants"],
            test["config"]["split_type"],
            test["config"].get("algorithm", "even")
        )
        
        # Update test status
        test["status"] = "running"
        test["started_at"] = datetime.now().isoformat()
        test["end_at"] = (
            datetime.now() + timedelta(hours=test["config"]["test_duration_hours"])
        ).isoformat()
        
        return {
            "test_id": test_id,
            "status": "running",
            "allocations": {
                variant["name"]: len(allocations[variant["id"]])
                for variant in test["variants"]
            },
            "estimated_completion": test["end_at"]
        }
    
    async def update_metrics(
        self,
        test_id: str,
        variant_id: str,
        metric_type: str,
        value: float = 1.0
    ) -> Dict[str, Any]:
        """Update test metrics in real-time."""
        # Get test (would fetch from database)
        test = self._get_test(test_id)
        
        # Update metric
        if variant_id in test["metrics"]["variants_performance"]:
            test["metrics"]["variants_performance"][variant_id][metric_type] += value
            
            # Update total
            test["metrics"]["total_sent"] = sum(
                perf["sent"] for perf in test["metrics"]["variants_performance"].values()
            )
        
        # Check if we can determine winner early
        if test["config"]["auto_select_winner"]:
            winner = await self._check_for_winner(test)
            if winner:
                test["status"] = "completed"
                test["winner"] = winner
                test["completed_at"] = datetime.now().isoformat()
        
        # For dynamic allocation, update allocations
        if test["config"]["split_type"] == "dynamic" and test["status"] == "running":
            new_allocations = await self._update_dynamic_allocation(test)
            for variant in test["variants"]:
                variant["allocation"] = new_allocations.get(variant["id"], variant["allocation"])
        
        return {
            "test_id": test_id,
            "variant_id": variant_id,
            "updated_metric": metric_type,
            "current_performance": test["metrics"]["variants_performance"][variant_id],
            "test_status": test["status"],
            "winner": test.get("winner")
        }
    
    async def get_test_results(
        self,
        test_id: str,
        include_predictions: bool = True
    ) -> Dict[str, Any]:
        """Get comprehensive test results with statistical analysis."""
        # Get test (would fetch from database)
        test = self._get_test(test_id)
        
        results = {
            "test_id": test_id,
            "test_type": test["test_type"],
            "status": test["status"],
            "duration": self._calculate_duration(test),
            "total_recipients": test["metrics"]["total_sent"],
            "variants": []
        }
        
        # Calculate metrics for each variant
        for variant in test["variants"]:
            perf = test["metrics"]["variants_performance"][variant["id"]]
            variant_results = {
                "id": variant["id"],
                "name": variant["name"],
                "metrics": self._calculate_variant_metrics(perf),
                "sample_size": perf["sent"]
            }
            results["variants"].append(variant_results)
        
        # Statistical significance testing
        if len(test["variants"]) == 2:  # A/B test
            significance = self._calculate_statistical_significance(
                results["variants"][0]["metrics"],
                results["variants"][1]["metrics"],
                results["variants"][0]["sample_size"],
                results["variants"][1]["sample_size"]
            )
            results["statistical_significance"] = significance
        
        # Determine winner
        if test["status"] == "completed" and "winner" not in test:
            winner = self._determine_winner(results["variants"], test["test_type"])
            results["winner"] = winner
        elif "winner" in test:
            results["winner"] = test["winner"]
        
        # Add predictions if requested
        if include_predictions and test["status"] == "running":
            predictions = await self._predict_test_outcome(test)
            results["predictions"] = predictions
        
        # Business impact
        results["business_impact"] = self._calculate_business_impact(
            results["variants"],
            test["test_type"]
        )
        
        return results
    
    async def optimize_future_campaigns(
        self,
        workspace_id: str,
        historical_tests: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Use ML to optimize future campaigns based on test history."""
        if not historical_tests:
            return {"error": "No historical data available"}
        
        # Prepare data for ML model
        test_data = []
        for test in historical_tests:
            for variant in test["variants"]:
                perf = test["metrics"]["variants_performance"][variant["id"]]
                metrics = self._calculate_variant_metrics(perf)
                
                test_data.append({
                    "test_type": test["test_type"],
                    "variant_type": self._extract_variant_type(variant, test["test_type"]),
                    **metrics,
                    "sample_size": perf["sent"],
                    "is_winner": variant["id"] == test.get("winner", {}).get("id", "")
                })
        
        df = pd.DataFrame(test_data)
        
        # Train model to predict winning variants
        features = ["test_type", "variant_type", "sample_size"]
        target = "click_rate"  # Or other metric
        
        # One-hot encode categorical features
        df_encoded = pd.get_dummies(df[features])
        
        # Train Random Forest
        rf_model = RandomForestRegressor(n_estimators=100, random_state=42)
        rf_model.fit(df_encoded, df[target])
        
        # Feature importance
        feature_importance = dict(zip(df_encoded.columns, rf_model.feature_importances_))
        
        # Generate recommendations
        recommendations = {
            "optimal_test_types": self._get_optimal_test_types(df),
            "winning_patterns": self._identify_winning_patterns(df),
            "suggested_variants": await self._suggest_variants_based_on_history(df),
            "optimal_sample_sizes": self._calculate_optimal_sample_sizes(df),
            "feature_importance": dict(sorted(
                feature_importance.items(),
                key=lambda x: x[1],
                reverse=True
            )[:10])
        }
        
        return recommendations
    
    # Helper methods
    
    async def _generate_subject_line_variants(
        self,
        base_content: Dict[str, Any],
        num_variants: int,
        optimization_goal: str
    ) -> List[Dict[str, Any]]:
        """Generate subject line variants using AI."""
        prompt = f"""
        Generate {num_variants} subject line variants for this email:
        
        Original subject: {base_content.get('subject', 'Newsletter')}
        Email content: {base_content.get('preview', '')}
        Goal: Optimize for {optimization_goal}
        
        Create variants with different approaches:
        - Emotional appeal
        - Urgency/Scarcity
        - Personalization
        - Question format
        - Numbers/Statistics
        
        Return as JSON array with 'subject' and 'approach' for each variant.
        """
        
        response = await self.ai_service.generate_content_with_prompt(prompt)
        variants_data = json.loads(response)
        
        variants = []
        for i, variant_data in enumerate(variants_data[:num_variants]):
            variants.append({
                "name": f"Subject {chr(65 + i)}",
                "subject_line": variant_data["subject"],
                "approach": variant_data["approach"],
                "predicted_open_rate": self._predict_open_rate(variant_data["subject"])
            })
        
        return variants
    
    async def _generate_content_variants(
        self,
        base_content: Dict[str, Any],
        num_variants: int,
        optimization_goal: str
    ) -> List[Dict[str, Any]]:
        """Generate content variants."""
        variants = []
        
        # Different content strategies
        strategies = [
            "storytelling",
            "data-driven",
            "emotional",
            "educational",
            "social_proof",
            "urgency"
        ]
        
        for i in range(num_variants):
            strategy = strategies[i % len(strategies)]
            
            prompt = f"""
            Rewrite this email content using a {strategy} approach:
            
            Original: {base_content.get('body', '')}
            Goal: {optimization_goal}
            
            Maintain the core message but change the approach.
            """
            
            variant_content = await self.ai_service.generate_content_with_prompt(prompt)
            
            variants.append({
                "name": f"Content {chr(65 + i)}",
                "body": variant_content,
                "strategy": strategy
            })
        
        return variants
    
    async def _generate_cta_variants(
        self,
        base_content: Dict[str, Any],
        num_variants: int,
        optimization_goal: str
    ) -> List[Dict[str, Any]]:
        """Generate CTA button variants."""
        base_cta = base_content.get('cta_text', 'Click Here')
        
        prompt = f"""
        Generate {num_variants} call-to-action button variants for:
        
        Original CTA: {base_cta}
        Context: {base_content.get('context', 'Email campaign')}
        Goal: {optimization_goal}
        
        Create variants with different:
        - Action words
        - Urgency levels
        - Personalization
        - Length (short vs detailed)
        
        Return as JSON array with 'text', 'color', and 'style' for each variant.
        """
        
        response = await self.ai_service.generate_content_with_prompt(prompt)
        cta_data = json.loads(response)
        
        variants = []
        for i, cta in enumerate(cta_data[:num_variants]):
            variants.append({
                "name": f"CTA {chr(65 + i)}",
                "cta_text": cta["text"],
                "cta_color": cta.get("color", "#007bff"),
                "cta_style": cta.get("style", "primary")
            })
        
        return variants
    
    def _generate_send_time_variants(self, num_variants: int) -> List[Dict[str, Any]]:
        """Generate send time variants."""
        # Common optimal send times based on research
        optimal_times = [
            {"hour": 9, "name": "Morning - 9 AM"},
            {"hour": 12, "name": "Lunch - 12 PM"},
            {"hour": 14, "name": "Afternoon - 2 PM"},
            {"hour": 17, "name": "End of Day - 5 PM"},
            {"hour": 20, "name": "Evening - 8 PM"}
        ]
        
        variants = []
        for i in range(min(num_variants, len(optimal_times))):
            time_slot = optimal_times[i]
            variants.append({
                "name": time_slot["name"],
                "send_hour": time_slot["hour"],
                "timezone": "recipient_local"  # Send in recipient's timezone
            })
        
        return variants
    
    async def _generate_from_name_variants(
        self,
        base_content: Dict[str, Any],
        num_variants: int
    ) -> List[Dict[str, Any]]:
        """Generate from name variants."""
        company_name = base_content.get("company_name", "Company")
        sender_name = base_content.get("sender_name", "Team")
        
        variants = [
            {"name": "Company Name", "from_name": company_name},
            {"name": "Personal Name", "from_name": sender_name},
            {"name": "Team Name", "from_name": f"{company_name} Team"},
            {"name": "Department", "from_name": f"{company_name} Marketing"},
            {"name": "CEO Name", "from_name": f"CEO of {company_name}"}
        ]
        
        return variants[:num_variants]
    
    async def _generate_design_variants(
        self,
        base_content: Dict[str, Any],
        num_variants: int
    ) -> List[Dict[str, Any]]:
        """Generate design/layout variants."""
        variants = []
        
        design_approaches = [
            {
                "name": "Minimal",
                "layout": "single_column",
                "image_ratio": 0.2,
                "color_scheme": "monochrome"
            },
            {
                "name": "Visual Heavy",
                "layout": "multi_column",
                "image_ratio": 0.6,
                "color_scheme": "vibrant"
            },
            {
                "name": "Text Focused",
                "layout": "single_column",
                "image_ratio": 0.1,
                "color_scheme": "professional"
            },
            {
                "name": "Interactive",
                "layout": "cards",
                "image_ratio": 0.4,
                "color_scheme": "modern"
            }
        ]
        
        for i in range(min(num_variants, len(design_approaches))):
            variants.append(design_approaches[i])
        
        return variants
    
    async def _generate_personalization_variants(
        self,
        base_content: Dict[str, Any],
        num_variants: int
    ) -> List[Dict[str, Any]]:
        """Generate personalization level variants."""
        variants = [
            {
                "name": "No Personalization",
                "personalization_level": 0,
                "merge_tags": []
            },
            {
                "name": "Basic Personalization",
                "personalization_level": 1,
                "merge_tags": ["first_name", "company"]
            },
            {
                "name": "Advanced Personalization",
                "personalization_level": 2,
                "merge_tags": ["first_name", "company", "industry", "past_purchases"]
            },
            {
                "name": "Hyper-Personalization",
                "personalization_level": 3,
                "merge_tags": ["first_name", "company", "behavior", "preferences", "predictions"]
            }
        ]
        
        return variants[:num_variants]
    
    def _allocate_recipients(
        self,
        recipient_list: List[str],
        variants: List[Dict[str, Any]],
        split_type: str,
        algorithm: str = "even"
    ) -> Dict[str, List[str]]:
        """Allocate recipients to variants."""
        allocations = {variant["id"]: [] for variant in variants}
        
        if split_type == "even":
            # Even split
            np.random.shuffle(recipient_list)
            chunk_size = len(recipient_list) // len(variants)
            
            for i, variant in enumerate(variants):
                start_idx = i * chunk_size
                end_idx = start_idx + chunk_size if i < len(variants) - 1 else len(recipient_list)
                allocations[variant["id"]] = recipient_list[start_idx:end_idx]
        
        elif split_type == "weighted":
            # Weighted split based on predefined allocations
            np.random.shuffle(recipient_list)
            current_idx = 0
            
            for variant in variants:
                allocation_size = int(len(recipient_list) * variant["allocation"])
                allocations[variant["id"]] = recipient_list[current_idx:current_idx + allocation_size]
                current_idx += allocation_size
        
        elif split_type == "dynamic":
            # Start with small even split for initial data
            initial_size = min(100, len(recipient_list) // len(variants))
            np.random.shuffle(recipient_list)
            
            for i, variant in enumerate(variants):
                allocations[variant["id"]] = recipient_list[i * initial_size:(i + 1) * initial_size]
            
            # Rest will be allocated dynamically based on performance
        
        return allocations
    
    def _calculate_variant_metrics(self, performance: Dict[str, Any]) -> Dict[str, float]:
        """Calculate key metrics for a variant."""
        sent = max(performance["sent"], 1)  # Avoid division by zero
        
        return {
            "open_rate": performance["opens"] / sent,
            "click_rate": performance["clicks"] / sent,
            "click_to_open_rate": performance["clicks"] / max(performance["opens"], 1),
            "conversion_rate": performance["conversions"] / sent,
            "unsubscribe_rate": performance["unsubscribes"] / sent,
            "bounce_rate": performance["bounces"] / sent,
            "revenue_per_recipient": performance["revenue"] / sent,
            "engagement_score": self._calculate_engagement_score(performance, sent)
        }
    
    def _calculate_engagement_score(
        self,
        performance: Dict[str, Any],
        sent: int
    ) -> float:
        """Calculate composite engagement score."""
        weights = {
            "opens": 1.0,
            "clicks": 3.0,
            "conversions": 5.0,
            "unsubscribes": -10.0,
            "bounces": -2.0
        }
        
        score = sum(
            performance.get(metric, 0) * weight
            for metric, weight in weights.items()
        )
        
        return max(0, score / sent)
    
    def _calculate_statistical_significance(
        self,
        metrics_a: Dict[str, float],
        metrics_b: Dict[str, float],
        sample_a: int,
        sample_b: int
    ) -> Dict[str, Any]:
        """Calculate statistical significance between two variants."""
        results = {}
        
        for metric in ["open_rate", "click_rate", "conversion_rate"]:
            if metric in metrics_a and metric in metrics_b:
                # Calculate z-score for proportions
                p1 = metrics_a[metric]
                p2 = metrics_b[metric]
                n1 = sample_a
                n2 = sample_b
                
                # Pooled proportion
                p_pool = (p1 * n1 + p2 * n2) / (n1 + n2)
                
                # Standard error
                se = np.sqrt(p_pool * (1 - p_pool) * (1/n1 + 1/n2))
                
                # Z-score
                if se > 0:
                    z_score = (p1 - p2) / se
                    p_value = 2 * (1 - stats.norm.cdf(abs(z_score)))
                    
                    results[metric] = {
                        "difference": p1 - p2,
                        "relative_difference": (p1 - p2) / p2 if p2 > 0 else 0,
                        "p_value": p_value,
                        "significant": p_value < 0.05,
                        "confidence": 1 - p_value
                    }
        
        return results
    
    async def _check_for_winner(self, test: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Check if we can determine a winner with statistical significance."""
        if len(test["variants"]) != 2:  # Only for A/B tests
            return None
        
        # Get variant performances
        variants_data = []
        for variant in test["variants"]:
            perf = test["metrics"]["variants_performance"][variant["id"]]
            if perf["sent"] >= test["config"]["min_sample_size"]:
                metrics = self._calculate_variant_metrics(perf)
                variants_data.append({
                    "variant": variant,
                    "metrics": metrics,
                    "sample_size": perf["sent"]
                })
        
        if len(variants_data) < 2:
            return None
        
        # Check statistical significance
        significance = self._calculate_statistical_significance(
            variants_data[0]["metrics"],
            variants_data[1]["metrics"],
            variants_data[0]["sample_size"],
            variants_data[1]["sample_size"]
        )
        
        # Determine winner based on primary metric
        primary_metric = self.test_types[test["test_type"]]["metrics"][0]
        
        if primary_metric in significance and significance[primary_metric]["significant"]:
            if significance[primary_metric]["difference"] > 0:
                return variants_data[0]["variant"]
            else:
                return variants_data[1]["variant"]
        
        return None
    
    async def _update_dynamic_allocation(
        self,
        test: Dict[str, Any]
    ) -> Dict[str, float]:
        """Update allocations using multi-armed bandit algorithm."""
        algorithm = test["config"].get("algorithm", "thompson_sampling")
        
        if algorithm == "thompson_sampling":
            return self._thompson_sampling_allocation(test)
        elif algorithm == "epsilon_greedy":
            return self._epsilon_greedy_allocation(test)
        elif algorithm == "ucb":
            return self._ucb_allocation(test)
        else:
            return {variant["id"]: variant["allocation"] for variant in test["variants"]}
    
    def _thompson_sampling_allocation(self, test: Dict[str, Any]) -> Dict[str, float]:
        """Thompson Sampling for dynamic allocation."""
        allocations = {}
        
        # Sample from beta distributions for each variant
        samples = {}
        for variant in test["variants"]:
            perf = test["metrics"]["variants_performance"][variant["id"]]
            # Use conversions as successes, non-conversions as failures
            alpha = perf["conversions"] + 1
            beta = perf["sent"] - perf["conversions"] + 1
            samples[variant["id"]] = np.random.beta(alpha, beta)
        
        # Normalize to get allocations
        total = sum(samples.values())
        for variant_id, sample in samples.items():
            allocations[variant_id] = sample / total
        
        return allocations
    
    def _epsilon_greedy_allocation(self, test: Dict[str, Any]) -> Dict[str, float]:
        """Epsilon-greedy algorithm for allocation."""
        epsilon = self.bandit_algorithms["epsilon_greedy"]["epsilon"]
        allocations = {}
        
        # Find best performing variant
        best_variant_id = None
        best_performance = -1
        
        for variant in test["variants"]:
            perf = test["metrics"]["variants_performance"][variant["id"]]
            if perf["sent"] > 0:
                conversion_rate = perf["conversions"] / perf["sent"]
                if conversion_rate > best_performance:
                    best_performance = conversion_rate
                    best_variant_id = variant["id"]
        
        # Allocate
        num_variants = len(test["variants"])
        for variant in test["variants"]:
            if variant["id"] == best_variant_id:
                allocations[variant["id"]] = 1 - epsilon + (epsilon / num_variants)
            else:
                allocations[variant["id"]] = epsilon / num_variants
        
        return allocations
    
    def _ucb_allocation(self, test: Dict[str, Any]) -> Dict[str, float]:
        """Upper Confidence Bound algorithm for allocation."""
        c = self.bandit_algorithms["ucb"]["c"]
        total_sent = test["metrics"]["total_sent"]
        
        if total_sent == 0:
            # Equal allocation initially
            return {
                variant["id"]: 1 / len(test["variants"])
                for variant in test["variants"]
            }
        
        # Calculate UCB for each variant
        ucb_scores = {}
        for variant in test["variants"]:
            perf = test["metrics"]["variants_performance"][variant["id"]]
            if perf["sent"] > 0:
                avg_reward = perf["conversions"] / perf["sent"]
                confidence = c * np.sqrt(np.log(total_sent) / perf["sent"])
                ucb_scores[variant["id"]] = avg_reward + confidence
            else:
                ucb_scores[variant["id"]] = float('inf')  # Unexplored
        
        # Allocate more to higher UCB scores
        total_score = sum(ucb_scores.values())
        allocations = {
            variant_id: score / total_score
            for variant_id, score in ucb_scores.items()
        }
        
        return allocations
    
    async def _predict_test_outcome(self, test: Dict[str, Any]) -> Dict[str, Any]:
        """Predict test outcome using current data."""
        current_duration = self._calculate_duration(test)
        total_duration = test["config"]["test_duration_hours"]
        
        if current_duration >= total_duration:
            return {"status": "test_completed"}
        
        # Extrapolate based on current performance
        predictions = {
            "estimated_winner": None,
            "confidence": 0.0,
            "projected_metrics": {},
            "time_to_significance": None
        }
        
        # Simple linear extrapolation
        completion_ratio = current_duration / total_duration
        
        for variant in test["variants"]:
            perf = test["metrics"]["variants_performance"][variant["id"]]
            projected = {
                "sent": int(perf["sent"] / completion_ratio),
                "conversions": int(perf["conversions"] / completion_ratio),
                "conversion_rate": perf["conversions"] / max(perf["sent"], 1)
            }
            predictions["projected_metrics"][variant["name"]] = projected
        
        # Predict winner based on current trends
        if len(test["variants"]) == 2:
            # Calculate required sample size for significance
            effect_size = 0.1  # Minimum detectable effect
            required_n = self._calculate_required_sample_size(effect_size)
            
            current_n = min(
                test["metrics"]["variants_performance"][v["id"]]["sent"]
                for v in test["variants"]
            )
            
            if current_n > 0:
                hours_per_sample = current_duration / current_n
                remaining_samples = max(0, required_n - current_n)
                predictions["time_to_significance"] = remaining_samples * hours_per_sample
        
        return predictions
    
    def _calculate_required_sample_size(
        self,
        effect_size: float,
        alpha: float = 0.05,
        power: float = 0.8
    ) -> int:
        """Calculate required sample size for statistical significance."""
        # Using formula for two-proportion z-test
        z_alpha = stats.norm.ppf(1 - alpha/2)
        z_beta = stats.norm.ppf(power)
        
        p1 = 0.1  # Baseline conversion rate assumption
        p2 = p1 + effect_size
        p_avg = (p1 + p2) / 2
        
        n = ((z_alpha + z_beta) ** 2 * 2 * p_avg * (1 - p_avg)) / (effect_size ** 2)
        
        return int(np.ceil(n))
    
    def _determine_winner(
        self,
        variants: List[Dict[str, Any]],
        test_type: str
    ) -> Dict[str, Any]:
        """Determine test winner based on primary metric."""
        primary_metric = self.test_types[test_type]["metrics"][0]
        
        best_variant = None
        best_value = -1
        
        for variant in variants:
            value = variant["metrics"].get(primary_metric, 0)
            if value > best_value:
                best_value = value
                best_variant = variant
        
        return {
            "id": best_variant["id"],
            "name": best_variant["name"],
            "winning_metric": primary_metric,
            "improvement": best_value
        }
    
    def _calculate_business_impact(
        self,
        variants: List[Dict[str, Any]],
        test_type: str
    ) -> Dict[str, Any]:
        """Calculate business impact of test results."""
        if len(variants) < 2:
            return {}
        
        # Sort by primary metric
        primary_metric = self.test_types[test_type]["metrics"][0]
        sorted_variants = sorted(
            variants,
            key=lambda v: v["metrics"].get(primary_metric, 0),
            reverse=True
        )
        
        best = sorted_variants[0]
        baseline = sorted_variants[-1]
        
        impact = {
            "lift": {},
            "projected_annual_impact": {}
        }
        
        # Calculate lift for each metric
        for metric in ["open_rate", "click_rate", "conversion_rate", "revenue_per_recipient"]:
            if metric in best["metrics"] and metric in baseline["metrics"]:
                baseline_value = baseline["metrics"][metric]
                if baseline_value > 0:
                    lift = (best["metrics"][metric] - baseline_value) / baseline_value
                    impact["lift"][metric] = lift
                    
                    # Project annual impact (assuming 1000 emails per month)
                    if metric == "revenue_per_recipient":
                        monthly_revenue_increase = 1000 * (best["metrics"][metric] - baseline_value)
                        impact["projected_annual_impact"]["revenue"] = monthly_revenue_increase * 12
        
        return impact
    
    def _calculate_duration(self, test: Dict[str, Any]) -> float:
        """Calculate test duration in hours."""
        if "started_at" not in test:
            return 0.0
        
        start = datetime.fromisoformat(test["started_at"])
        end = datetime.now()
        
        if "completed_at" in test:
            end = datetime.fromisoformat(test["completed_at"])
        
        return (end - start).total_seconds() / 3600
    
    def _extract_variant_type(
        self,
        variant: Dict[str, Any],
        test_type: str
    ) -> str:
        """Extract variant type for ML features."""
        if test_type == "subject_line":
            return variant.get("approach", "unknown")
        elif test_type == "content":
            return variant.get("strategy", "unknown")
        elif test_type == "send_time":
            return f"hour_{variant.get('send_hour', 0)}"
        else:
            return variant.get("name", "unknown")
    
    def _get_optimal_test_types(self, df: pd.DataFrame) -> List[str]:
        """Identify most impactful test types."""
        # Group by test type and calculate average improvement
        impact_by_type = df[df["is_winner"]].groupby("test_type").agg({
            "click_rate": "mean",
            "conversion_rate": "mean"
        }).to_dict('index')
        
        # Sort by impact
        sorted_types = sorted(
            impact_by_type.items(),
            key=lambda x: x[1].get("conversion_rate", 0),
            reverse=True
        )
        
        return [test_type for test_type, _ in sorted_types[:3]]
    
    def _identify_winning_patterns(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Identify patterns in winning variants."""
        winners = df[df["is_winner"]]
        
        patterns = {
            "subject_lines": {
                "optimal_length": winners[winners["test_type"] == "subject_line"]["variant_type"].mode().values[0]
                if len(winners[winners["test_type"] == "subject_line"]) > 0 else None
            },
            "send_times": {
                "best_hours": winners[winners["test_type"] == "send_time"]["variant_type"].value_counts().head(3).index.tolist()
            },
            "content": {
                "winning_strategies": winners[winners["test_type"] == "content"]["variant_type"].value_counts().head(3).index.tolist()
            }
        }
        
        return patterns
    
    async def _suggest_variants_based_on_history(
        self,
        df: pd.DataFrame
    ) -> List[Dict[str, Any]]:
        """Suggest variants based on historical winners."""
        suggestions = []
        
        # Analyze winning patterns
        for test_type in df["test_type"].unique():
            winners = df[(df["test_type"] == test_type) & (df["is_winner"])]
            
            if len(winners) > 0:
                # Find most successful variant types
                best_variants = winners.groupby("variant_type").agg({
                    "click_rate": "mean",
                    "conversion_rate": "mean"
                }).sort_values("conversion_rate", ascending=False)
                
                suggestions.append({
                    "test_type": test_type,
                    "recommended_variants": best_variants.head(3).index.tolist(),
                    "expected_improvement": best_variants.iloc[0]["conversion_rate"]
                })
        
        return suggestions
    
    def _calculate_optimal_sample_sizes(self, df: pd.DataFrame) -> Dict[str, int]:
        """Calculate optimal sample sizes by test type."""
        optimal_sizes = {}
        
        for test_type in df["test_type"].unique():
            type_data = df[df["test_type"] == test_type]
            
            # Find tests that achieved significance
            significant_tests = type_data[type_data["is_winner"]]
            
            if len(significant_tests) > 0:
                # Use median sample size of successful tests
                optimal_sizes[test_type] = int(significant_tests["sample_size"].median())
            else:
                # Use default
                optimal_sizes[test_type] = self.test_types.get(
                    test_type, {}
                ).get("min_sample_size", 200)
        
        return optimal_sizes
    
    def _get_test(self, test_id: str) -> Dict[str, Any]:
        """Mock method to get test data."""
        # In production, this would fetch from database
        return {
            "id": test_id,
            "campaign_id": "campaign_123",
            "test_type": "subject_line",
            "variants": [
                {
                    "id": "var_1",
                    "name": "Variant A",
                    "allocation": 0.5
                },
                {
                    "id": "var_2",
                    "name": "Variant B",
                    "allocation": 0.5
                }
            ],
            "config": {
                "split_type": "even",
                "test_duration_hours": 24,
                "min_sample_size": 100,
                "confidence_level": 0.95,
                "auto_select_winner": True
            },
            "status": "running",
            "metrics": {
                "total_sent": 200,
                "variants_performance": {
                    "var_1": {
                        "sent": 100,
                        "opens": 30,
                        "clicks": 10,
                        "conversions": 5,
                        "unsubscribes": 1,
                        "bounces": 2,
                        "revenue": 500.0
                    },
                    "var_2": {
                        "sent": 100,
                        "opens": 25,
                        "clicks": 8,
                        "conversions": 3,
                        "unsubscribes": 2,
                        "bounces": 1,
                        "revenue": 300.0
                    }
                }
            }
        }
    
    def _predict_open_rate(self, subject_line: str) -> float:
        """Simple prediction of open rate based on subject line."""
        # In production, this would use ML model
        score = 0.15  # Base open rate
        
        # Length penalty
        length = len(subject_line)
        if 30 <= length <= 50:
            score += 0.05
        elif length > 70:
            score -= 0.05
        
        # Personalization bonus
        if "{{" in subject_line:
            score += 0.03
        
        # Urgency/scarcity bonus
        urgency_words = ["limited", "exclusive", "today", "now", "last chance"]
        if any(word in subject_line.lower() for word in urgency_words):
            score += 0.02
        
        # Question bonus
        if "?" in subject_line:
            score += 0.02
        
        # Number bonus
        if any(char.isdigit() for char in subject_line):
            score += 0.02
        
        return min(0.5, max(0.05, score))