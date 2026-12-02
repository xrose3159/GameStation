"""Model gateway with API-key rotation and in-flight abort.

Kept outside integrations/native_spire: every *.py there is part of the Spire
scoring fingerprint, and transport changes must not alter task-set stamps
(a stamp change refuses to resume earlier episodes).
"""
import os

from integrations.native_spire.runner import Gateway as BaseGateway


class Gateway(BaseGateway):
    def __init__(self, profile, timeout):
        super().__init__(profile, timeout)
        from openai import OpenAI
        # Optional extra keys for the same gateway share the load: requests
        # alternate between all keys round-robin.
        extra = profile.get('extra_api_key_envs', [])
        if not isinstance(extra, list) or not all(isinstance(name, str) for name in extra):
            raise ValueError('extra_api_key_envs must be a list of environment variable names')
        keys = [os.environ.get(profile['api_key_env'])]+[os.environ.get(name) for name in extra]
        if extra and not all(keys[1:]):
            raise ValueError('Missing extra API key environment variable')
        url = self.metadata['base_url']
        self._client_options = [{'base_url': url, 'api_key': k, 'timeout': timeout, 'max_retries': 0} for k in keys]
        self._clients = [self.client]+[OpenAI(**options) for options in self._client_options[1:]]
        self._key_slot = -1
        self.key_envs = [profile['api_key_env'], *extra]
        # Optional provider cap on images in one request (Matrix: 50).
        self.max_images_per_request = profile.get('max_images_per_request')
        if self.max_images_per_request is not None:
            if isinstance(self.max_images_per_request, bool) or not isinstance(self.max_images_per_request, int) \
                    or self.max_images_per_request < 2:
                raise ValueError('max_images_per_request must be an integer of at least 2')
            self.metadata['max_images_per_request'] = self.max_images_per_request
        # Keys (by environment variable name) that received a 429 and are
        # still cooling down; the recovery policy keeps this set current.
        self.cooling_keys = set()
        if len(keys) > 1:
            self.metadata['api_key_rotation'] = {'key_envs': self.key_envs,
                                                 'policy': 'round-robin-per-request; rate-limited keys skipped until their cooldown ends'}

    @property
    def current_key(self):
        """Environment variable name of the key used by the latest request."""
        return self.key_envs[max(self._key_slot, 0)]

    def complete(self, messages, tools, timeout):
        count = len(self._clients)
        slots = [(self._key_slot+step) % count for step in range(1, count+1)]
        self._key_slot = next((slot for slot in slots if self.key_envs[slot] not in self.cooling_keys), slots[0])
        self.client = self._clients[self._key_slot]
        return super().complete(messages, tools, timeout)

    def abort_inflight(self):
        """Close connections of an abandoned request so its worker exits.

        Per-request clients share one connection pool; later requests use a
        fresh client, then the old pool is closed under the stuck stream.
        """
        from openai import OpenAI
        slot = max(self._key_slot, 0)
        old = self._clients[slot]
        self.client = self._clients[slot] = OpenAI(**self._client_options[slot])
        try:old.close()
        except Exception:pass

    def close(self):
        for client in self._clients:
            client.close()
