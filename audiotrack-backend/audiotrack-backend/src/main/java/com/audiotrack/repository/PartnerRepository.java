
package com.audiotrack.repository;

import com.audiotrack.beans.Partner;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
public interface PartnerRepository extends JpaRepository<Partner, Long> {

    Optional<Partner> findByPartnerCode(String partnerCode);

    boolean existsByPartnerCode(String partnerCode);
}
