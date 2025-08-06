"""Tests for proxy validation in security utils."""

from unittest.mock import MagicMock, patch

from pattern_stack.atoms.security.utils import get_client_ip


class TestProxyValidation:
    """Test proxy chain validation and client IP extraction."""

    def test_trusted_proxy_validation_direct_ip(self):
        """Test validation with direct trusted proxy IP."""
        headers = {
            "X-Forwarded-For": "203.0.113.1, 10.0.0.2",
        }

        # Trust 10.0.0.2 as proxy
        ip = get_client_ip(
            headers, trusted_proxies=["10.0.0.2"], remote_addr="10.0.0.2"
        )

        assert ip == "203.0.113.1"

    def test_trusted_proxy_validation_untrusted(self):
        """Test validation with untrusted proxy."""
        headers = {
            "X-Forwarded-For": "203.0.113.1, 10.0.0.2",
        }

        # Don't trust the actual proxy
        ip = get_client_ip(
            headers,
            trusted_proxies=["192.168.1.1"],  # Different proxy
            remote_addr="10.0.0.2",
        )

        # Should return direct IP only
        assert ip == "10.0.0.2"

    def test_trusted_proxy_cidr_blocks(self):
        """Test validation with CIDR block trusted proxies."""
        headers = {
            "X-Forwarded-For": "203.0.113.1",
        }

        # Trust entire 10.0.0.0/24 network
        ip = get_client_ip(
            headers, trusted_proxies=["10.0.0.0/24"], remote_addr="10.0.0.50"
        )

        assert ip == "203.0.113.1"

    def test_trusted_proxy_cidr_not_matching(self):
        """Test CIDR block not matching."""
        headers = {
            "X-Forwarded-For": "203.0.113.1",
        }

        # Trust different network
        ip = get_client_ip(
            headers, trusted_proxies=["192.168.0.0/16"], remote_addr="10.0.0.50"
        )

        # Should return direct IP only
        assert ip == "10.0.0.50"

    def test_invalid_proxy_configuration(self):
        """Test handling of invalid proxy configuration."""
        headers = {
            "X-Forwarded-For": "203.0.113.1",
        }

        # Invalid proxy configurations
        with patch("pattern_stack.atoms.security.utils.logger") as mock_logger:
            ip = get_client_ip(
                headers,
                trusted_proxies=["not-an-ip", "256.256.256.256", "invalid/cidr"],
                remote_addr="10.0.0.1",
            )

            # Should still work but log warnings
            assert ip == "10.0.0.1"
            assert mock_logger.warning.called

    def test_proxy_chain_too_long(self):
        """Test rejection of proxy chains that are too long."""
        # Chain with 5 IPs (too long for default config)
        headers = {
            "X-Forwarded-For": "1.1.1.1, 2.2.2.2, 3.3.3.3, 4.4.4.4, 5.5.5.5",
        }

        with patch("pattern_stack.atoms.security.utils.logger") as mock_logger:
            # Without trusted proxies, chain length is not validated
            ip = get_client_ip(headers)
            assert ip == "1.1.1.1"  # First IP returned

        # Now test with trusted proxies and short limit
        with patch(
            "pattern_stack.atoms.security.utils.get_cached_auth_config"
        ) as mock_config:
            config = MagicMock()
            config.limits.max_proxy_chain_length = 3
            config.limits.trusted_proxy_networks = []
            mock_config.return_value = config

            with patch("pattern_stack.atoms.security.utils.logger") as mock_logger:
                # Request from untrusted proxy returns direct IP
                ip = get_client_ip(
                    headers,
                    trusted_proxies=["10.0.0.1"],
                    remote_addr="192.168.1.1",  # Not trusted
                )
                assert ip == "192.168.1.1"  # Returns direct IP

                # Request from trusted proxy with too long chain
                ip = get_client_ip(
                    headers,
                    trusted_proxies=["10.0.0.1"],
                    remote_addr="10.0.0.1",  # Trusted
                )
                assert ip is None  # Chain too long
                mock_logger.warning.assert_called()

    def test_invalid_ips_in_proxy_chain(self):
        """Test handling of invalid IPs in proxy chain."""
        headers = {
            "X-Forwarded-For": "203.0.113.1, not-an-ip, 10.0.0.2",
        }

        with patch("pattern_stack.atoms.security.utils.logger") as mock_logger:
            ip = get_client_ip(
                headers, trusted_proxies=["10.0.0.1"], remote_addr="10.0.0.1"
            )

            assert ip is None
            mock_logger.warning.assert_called()

    def test_invalid_x_real_ip(self):
        """Test handling of invalid X-Real-IP header."""
        headers = {
            "X-Real-IP": "not-an-ip-address",
        }

        with patch("pattern_stack.atoms.security.utils.logger") as mock_logger:
            ip = get_client_ip(headers, remote_addr="10.0.0.1")

            # Should fall back to remote addr
            assert ip == "10.0.0.1"
            mock_logger.warning.assert_called()

    def test_proxy_without_trusted_config(self):
        """Test proxy headers processed without trusted proxy config."""
        headers = {
            "X-Forwarded-For": "203.0.113.1, 10.0.0.2",
        }

        # No trusted proxies configured
        ip = get_client_ip(headers, remote_addr="10.0.0.1")

        # Should still extract from X-Forwarded-For
        assert ip == "203.0.113.1"

    def test_x_real_ip_with_validation(self):
        """Test X-Real-IP validation with trusted proxies."""
        headers = {
            "X-Real-IP": "203.0.113.1",
        }

        # Trust the proxy
        ip = get_client_ip(
            headers, trusted_proxies=["10.0.0.1"], remote_addr="10.0.0.1"
        )

        assert ip == "203.0.113.1"

    def test_config_trusted_proxy_networks(self):
        """Test using configured trusted proxy networks."""
        with patch(
            "pattern_stack.atoms.security.utils.get_cached_auth_config"
        ) as mock_config:
            config = MagicMock()
            config.limits.trusted_proxy_networks = ["172.16.0.0/12", "10.0.0.0/8"]
            config.limits.max_proxy_chain_length = 5
            mock_config.return_value = config

            headers = {
                "X-Forwarded-For": "203.0.113.1",
            }

            # When no trusted_proxies param, config is used
            # Proxy in configured trusted range
            ip = get_client_ip(headers, remote_addr="172.16.5.10")
            assert ip == "203.0.113.1"

            # When no trusted_proxies param and proxy not in trusted range
            # Should return direct IP (security: don't trust headers from untrusted proxies)
            ip = get_client_ip(headers, remote_addr="192.168.1.1")
            assert ip == "192.168.1.1"  # Direct IP returned, X-Forwarded-For ignored

    def test_empty_proxy_chain(self):
        """Test handling of empty proxy chain."""
        headers = {
            "X-Forwarded-For": "  ",  # Only whitespace
        }

        ip = get_client_ip(headers, remote_addr="10.0.0.1")
        assert ip == "10.0.0.1"

    def test_ipv6_in_proxy_chain(self):
        """Test handling of IPv6 addresses in proxy chain."""
        headers = {
            "X-Forwarded-For": "2001:db8::1, 10.0.0.2",
        }

        # Should handle IPv6
        ip = get_client_ip(headers)
        assert ip == "2001:db8::1"

    def test_ipv6_trusted_proxy(self):
        """Test IPv6 trusted proxy."""
        headers = {
            "X-Forwarded-For": "203.0.113.1",
        }

        ip = get_client_ip(
            headers, trusted_proxies=["2001:db8::1"], remote_addr="2001:db8::1"
        )

        assert ip == "203.0.113.1"

    def test_mixed_valid_invalid_proxy_config(self):
        """Test mixed valid and invalid proxy configurations."""
        headers = {
            "X-Forwarded-For": "203.0.113.1",
        }

        # Mix of valid and invalid configs
        ip = get_client_ip(
            headers,
            trusted_proxies=["10.0.0.1", "invalid-ip", "192.168.1.0/24"],
            remote_addr="10.0.0.1",
        )

        # Should still work with valid proxy
        assert ip == "203.0.113.1"

    def test_fallback_to_none(self):
        """Test fallback to None when no IP available."""
        headers: dict[str, str] = {}

        ip = get_client_ip(headers, remote_addr="")
        assert ip is None

    def test_validate_chain_without_trusted_proxies(self):
        """Test that chain validation is skipped without trusted proxies."""
        headers = {
            "X-Forwarded-For": "1.1.1.1, invalid-ip, 3.3.3.3",
        }

        # Without trusted proxies, invalid IPs should be ignored
        ip = get_client_ip(headers)
        assert ip == "1.1.1.1"  # First IP returned despite invalid entries

    def test_complex_proxy_scenario(self):
        """Test complex real-world proxy scenario."""
        with patch(
            "pattern_stack.atoms.security.utils.get_cached_auth_config"
        ) as mock_config:
            config = MagicMock()
            config.limits.trusted_proxy_networks = ["10.0.0.0/8", "172.16.0.0/12"]
            config.limits.max_proxy_chain_length = 10
            mock_config.return_value = config

            # Simulate request through multiple proxies
            headers = {
                "X-Forwarded-For": "86.75.30.9, 172.16.0.5, 10.0.0.3",
                "X-Real-IP": "86.75.30.9",
            }

            # Request comes from trusted proxy
            ip = get_client_ip(headers, remote_addr="10.0.0.1")
            assert ip == "86.75.30.9"  # Original client IP
